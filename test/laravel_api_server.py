#!/usr/bin/env python3
"""
Mock Laravel API Server
Simulates the Laravel webhook controller behavior
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import json
from datetime import datetime
import hashlib
import urllib.request
import urllib.error

N8N_WEBHOOK_URL = 'http://localhost:12001/webhook/contact-form'
N8N_WEBHOOK_SECRET = 'test-secret-key'

submission_cache = {}

class LaravelAPIHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path == '/api/webhook/contact-form':
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length)
            
            try:
                data = json.loads(body.decode('utf-8'))
                
                # Validate required fields
                errors = self.validate_form_data(data)
                if errors:
                    self.send_json_response(422, {'success': False, 'errors': errors})
                    return
                
                # Generate submission ID
                submission_id = self.generate_submission_id()
                
                # Check for duplicates
                cache_key = hashlib.md5(f"{data.get('email', '')}{data.get('message', '')}".encode()).hexdigest()
                if cache_key in submission_cache:
                    print(f"⚠️  Duplicate submission detected: {data.get('email')}")
                    self.send_json_response(200, {
                        'success': True,
                        'message': 'Form already submitted',
                        'submission_id': submission_cache[cache_key]
                    })
                    return
                
                # Prepare payload for n8n
                payload = {
                    'submission_id': submission_id,
                    'timestamp': datetime.now().isoformat(),
                    'form_data': {
                        'name': data.get('name'),
                        'email': data.get('email'),
                        'phone': data.get('phone'),
                        'company': data.get('company'),
                        'message': data.get('message'),
                    },
                    'metadata': {
                        'source': data.get('source', 'website'),
                        'ip_address': self.client_address[0],
                        'user_agent': self.headers.get('User-Agent', 'Unknown'),
                    },
                    'processing': {
                        'status': 'pending',
                        'ai_processed': False,
                        'sheets_synced': False,
                    }
                }
                
                # Send to n8n
                result = self.send_to_n8n(payload)
                
                if result['success']:
                    submission_cache[cache_key] = submission_id
                    print(f"✅ Form submission sent to n8n: {submission_id}")
                    print(f"   n8n Response: Score={result.get('response', {}).get('lead_score', 'N/A')}, Category={result.get('response', {}).get('category', 'N/A')}")
                    
                    self.send_json_response(200, {
                        'success': True,
                        'message': 'Thank you! Your message has been received.',
                        'submission_id': submission_id,
                        'n8n_response': result.get('response', {})
                    })
                else:
                    print(f"❌ Failed to send to n8n: {result.get('error')}")
                    # Still acknowledge to user (queue for retry in real implementation)
                    self.send_json_response(200, {
                        'success': True,
                        'message': 'Thank you! Your message has been received.',
                        'submission_id': submission_id,
                        'warning': 'Processing delayed'
                    })
                
            except json.JSONDecodeError:
                self.send_json_response(400, {'success': False, 'error': 'Invalid JSON'})
        else:
            self.send_response(404)
            self.end_headers()
    
    def do_GET(self):
        if self.path == '/api/webhook/health':
            self.send_json_response(200, {
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'n8n_configured': bool(N8N_WEBHOOK_URL),
                'submissions_cached': len(submission_cache)
            })
        else:
            self.send_response(404)
            self.end_headers()
    
    def validate_form_data(self, data):
        errors = {}
        if not data.get('name'):
            errors['name'] = 'Name is required'
        if not data.get('email'):
            errors['email'] = 'Email is required'
        elif '@' not in data.get('email', ''):
            errors['email'] = 'Invalid email format'
        if not data.get('message'):
            errors['message'] = 'Message is required'
        return errors
    
    def generate_submission_id(self):
        import random
        chars = '0123456789ABCDEF'
        random_part = ''.join(random.choice(chars) for _ in range(8))
        return f'LEAD-{random_part}'
    
    def send_to_n8n(self, payload):
        try:
            data = json.dumps(payload).encode('utf-8')
            req = urllib.request.Request(
                N8N_WEBHOOK_URL,
                data=data,
                headers={
                    'Content-Type': 'application/json',
                    'X-Webhook-Secret': N8N_WEBHOOK_SECRET,
                }
            )
            
            with urllib.request.urlopen(req, timeout=30) as response:
                response_data = json.loads(response.read().decode('utf-8'))
                return {'success': True, 'response': response_data}
                
        except urllib.error.URLError as e:
            return {'success': False, 'error': str(e)}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def send_json_response(self, status_code, data):
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    
    def log_message(self, format, *args):
        pass

if __name__ == '__main__':
    port = 12000
    server = HTTPServer(('0.0.0.0', port), LaravelAPIHandler)
    print(f"🚀 Mock Laravel API Server running on port {port}")
    print(f"   Form endpoint: http://localhost:{port}/api/webhook/contact-form")
    print(f"   Health check: http://localhost:{port}/api/webhook/health")
    print(f"   n8n target: {N8N_WEBHOOK_URL}")
    print("\nWaiting for form submissions...\n")
    server.serve_forever()

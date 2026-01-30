#!/usr/bin/env python3
"""
Mock n8n Webhook Server
Simulates n8n receiving webhooks and processing with AI
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import json
from datetime import datetime

received_submissions = []

class N8nWebhookHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path == '/webhook/contact-form':
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length)
            
            try:
                data = json.loads(body.decode('utf-8'))
                
                webhook_secret = self.headers.get('X-Webhook-Secret', '')
                if webhook_secret != 'test-secret-key':
                    self.send_response(401)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({'error': 'Invalid webhook secret'}).encode())
                    return
                
                ai_result = self.simulate_ai_processing(data)
                
                processed_data = {
                    **data,
                    'ai_enrichment': ai_result,
                    'processed_at': datetime.now().isoformat()
                }
                received_submissions.append(processed_data)
                
                print(f"\n✅ Received submission: {data.get('submission_id', 'unknown')}")
                print(f"   Name: {data.get('form_data', {}).get('name', 'N/A')}")
                print(f"   Email: {data.get('form_data', {}).get('email', 'N/A')}")
                print(f"   AI Score: {ai_result['lead_score']}")
                print(f"   Category: {ai_result['category']}")
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                response = {
                    'success': True,
                    'message': 'Lead processed successfully',
                    'submission_id': data.get('submission_id'),
                    'lead_score': ai_result['lead_score'],
                    'category': ai_result['category']
                }
                self.wfile.write(json.dumps(response).encode())
                
            except json.JSONDecodeError:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': 'Invalid JSON'}).encode())
        else:
            self.send_response(404)
            self.end_headers()
    
    def do_GET(self):
        if self.path == '/submissions':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(received_submissions, indent=2).encode())
        elif self.path == '/health':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'status': 'healthy', 'submissions_count': len(received_submissions)}).encode())
        else:
            self.send_response(404)
            self.end_headers()
    
    def simulate_ai_processing(self, data):
        message = data.get('form_data', {}).get('message', '').lower()
        
        score = 5
        if any(word in message for word in ['urgent', 'asap', 'immediately', 'budget']):
            score += 3
        if any(word in message for word in ['interested', 'need', 'looking for']):
            score += 2
        if data.get('form_data', {}).get('company'):
            score += 1
        if data.get('form_data', {}).get('phone'):
            score += 1
        
        score = min(10, max(1, score))
        
        if score >= 8:
            category, priority = 'Hot Lead', 'High'
        elif score >= 5:
            category, priority = 'Warm Lead', 'Medium'
        else:
            category, priority = 'Cold Lead', 'Low'
        
        tags = []
        if 'pricing' in message or 'budget' in message:
            tags.append('pricing-inquiry')
        if 'demo' in message:
            tags.append('demo-request')
        if not tags:
            tags.append('general-inquiry')
        
        return {
            'lead_score': score,
            'category': category,
            'priority': priority,
            'tags': tags,
            'summary': f"Inquiry from {data.get('form_data', {}).get('name', 'Unknown')}",
            'recommended_action': 'Follow up within 24 hours' if score >= 7 else 'Add to nurture sequence',
            'sentiment': 'positive' if score >= 6 else 'neutral'
        }
    
    def log_message(self, format, *args):
        pass

if __name__ == '__main__':
    port = 12001
    server = HTTPServer(('0.0.0.0', port), N8nWebhookHandler)
    print(f"🚀 Mock n8n Server running on port {port}")
    print(f"   Webhook URL: http://localhost:{port}/webhook/contact-form")
    print(f"   View submissions: http://localhost:{port}/submissions")
    print("\nWaiting for webhook requests...\n")
    server.serve_forever()

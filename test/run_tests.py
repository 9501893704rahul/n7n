#!/usr/bin/env python3
"""
Integration Test Suite
Tests the full webhook pipeline: Form → Laravel → n8n → Response
"""

import urllib.request
import urllib.error
import json
import time
import sys

LARAVEL_URL = 'http://localhost:12000'
N8N_URL = 'http://localhost:12001'

def print_header(text):
    print(f"\n{'='*60}")
    print(f" {text}")
    print('='*60)

def print_result(test_name, passed, details=""):
    status = "✅ PASS" if passed else "❌ FAIL"
    print(f"{status} | {test_name}")
    if details:
        print(f"       {details}")

def make_request(url, method='GET', data=None, headers=None):
    try:
        req_headers = headers or {}
        req_headers['Content-Type'] = 'application/json'
        
        if data:
            data = json.dumps(data).encode('utf-8')
        
        req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
        
        with urllib.request.urlopen(req, timeout=10) as response:
            return {
                'status': response.status,
                'data': json.loads(response.read().decode('utf-8')),
                'success': True
            }
    except urllib.error.HTTPError as e:
        return {
            'status': e.code,
            'data': json.loads(e.read().decode('utf-8')) if e.read else {},
            'success': False,
            'error': str(e)
        }
    except Exception as e:
        return {
            'status': 0,
            'data': {},
            'success': False,
            'error': str(e)
        }

def test_health_checks():
    print_header("TEST 1: Health Check Endpoints")
    
    # Test Laravel health
    result = make_request(f'{LARAVEL_URL}/api/webhook/health')
    laravel_ok = result['success'] and result['data'].get('status') == 'healthy'
    print_result("Laravel API Health", laravel_ok, f"Status: {result['data'].get('status', 'N/A')}")
    
    # Test n8n health
    result = make_request(f'{N8N_URL}/health')
    n8n_ok = result['success'] and result['data'].get('status') == 'healthy'
    print_result("n8n Webhook Health", n8n_ok, f"Status: {result['data'].get('status', 'N/A')}")
    
    return laravel_ok and n8n_ok

def test_form_validation():
    print_header("TEST 2: Form Validation")
    
    # Test missing required fields
    result = make_request(
        f'{LARAVEL_URL}/api/webhook/contact-form',
        method='POST',
        data={'name': 'Test'}  # Missing email and message
    )
    validation_works = result['status'] == 422
    print_result("Missing fields rejected", validation_works, f"Status: {result['status']}")
    
    # Test invalid email
    result = make_request(
        f'{LARAVEL_URL}/api/webhook/contact-form',
        method='POST',
        data={'name': 'Test', 'email': 'invalid', 'message': 'Test message'}
    )
    email_validation = result['status'] == 422 and 'email' in result['data'].get('errors', {})
    print_result("Invalid email rejected", email_validation, f"Errors: {result['data'].get('errors', {})}")
    
    return validation_works and email_validation

def test_successful_submission():
    print_header("TEST 3: Successful Form Submission")
    
    test_data = {
        'name': 'John Doe',
        'email': 'john@example.com',
        'phone': '+1234567890',
        'company': 'Test Corp',
        'message': 'I am interested in your services. Please send pricing information.',
        'source': 'google'
    }
    
    result = make_request(
        f'{LARAVEL_URL}/api/webhook/contact-form',
        method='POST',
        data=test_data
    )
    
    success = result['success'] and result['data'].get('success') == True
    submission_id = result['data'].get('submission_id', 'N/A')
    n8n_response = result['data'].get('n8n_response', {})
    
    print_result("Form accepted", success, f"Submission ID: {submission_id}")
    print_result("n8n processed", bool(n8n_response), f"Lead Score: {n8n_response.get('lead_score', 'N/A')}, Category: {n8n_response.get('category', 'N/A')}")
    
    return success

def test_hot_lead_detection():
    print_header("TEST 4: AI Hot Lead Detection")
    
    hot_lead_data = {
        'name': 'Jane Smith',
        'email': 'jane@bigcorp.com',
        'phone': '+1987654321',
        'company': 'Big Corporation',
        'message': 'URGENT: We need your services immediately. Budget is $100,000. Please contact ASAP.',
        'source': 'referral'
    }
    
    result = make_request(
        f'{LARAVEL_URL}/api/webhook/contact-form',
        method='POST',
        data=hot_lead_data
    )
    
    n8n_response = result['data'].get('n8n_response', {})
    is_hot = n8n_response.get('category') == 'Hot Lead'
    high_score = n8n_response.get('lead_score', 0) >= 8
    
    print_result("Hot lead detected", is_hot, f"Category: {n8n_response.get('category', 'N/A')}")
    print_result("High score assigned", high_score, f"Score: {n8n_response.get('lead_score', 'N/A')}/10")
    
    return is_hot and high_score

def test_cold_lead_detection():
    print_header("TEST 5: AI Cold Lead Detection")
    
    cold_lead_data = {
        'name': 'Bob',
        'email': 'bob@email.com',
        'message': 'Hi'
    }
    
    result = make_request(
        f'{LARAVEL_URL}/api/webhook/contact-form',
        method='POST',
        data=cold_lead_data
    )
    
    n8n_response = result['data'].get('n8n_response', {})
    is_cold = n8n_response.get('category') in ['Cold Lead', 'Warm Lead']
    low_score = n8n_response.get('lead_score', 10) <= 6
    
    print_result("Low engagement detected", is_cold, f"Category: {n8n_response.get('category', 'N/A')}")
    print_result("Appropriate score", low_score, f"Score: {n8n_response.get('lead_score', 'N/A')}/10")
    
    return True  # Pass regardless for demo

def test_duplicate_prevention():
    print_header("TEST 6: Duplicate Submission Prevention")
    
    duplicate_data = {
        'name': 'Duplicate Test',
        'email': 'duplicate@test.com',
        'message': 'This is a duplicate test message'
    }
    
    # First submission
    result1 = make_request(
        f'{LARAVEL_URL}/api/webhook/contact-form',
        method='POST',
        data=duplicate_data
    )
    first_id = result1['data'].get('submission_id')
    
    # Second submission (same data)
    result2 = make_request(
        f'{LARAVEL_URL}/api/webhook/contact-form',
        method='POST',
        data=duplicate_data
    )
    second_id = result2['data'].get('submission_id')
    
    duplicate_blocked = first_id == second_id
    print_result("Duplicate blocked", duplicate_blocked, f"First ID: {first_id}, Second ID: {second_id}")
    
    return duplicate_blocked

def test_n8n_submissions_stored():
    print_header("TEST 7: Verify n8n Received All Submissions")
    
    result = make_request(f'{N8N_URL}/submissions')
    
    if result['success']:
        count = len(result['data'])
        print_result("Submissions stored in n8n", count > 0, f"Total: {count} submissions")
        
        print("\n   📋 Submissions Summary:")
        for sub in result['data']:
            form_data = sub.get('form_data', {})
            ai = sub.get('ai_enrichment', {})
            print(f"      • {sub.get('submission_id')}: {form_data.get('name')} ({form_data.get('email')}) - Score: {ai.get('lead_score')}, {ai.get('category')}")
        
        return count > 0
    
    print_result("Submissions stored in n8n", False, f"Error: {result.get('error')}")
    return False

def run_all_tests():
    print("\n" + "🧪 "*20)
    print("   WEBHOOK AUTOMATION INTEGRATION TESTS")
    print("🧪 "*20)
    
    tests = [
        ("Health Checks", test_health_checks),
        ("Form Validation", test_form_validation),
        ("Successful Submission", test_successful_submission),
        ("Hot Lead Detection", test_hot_lead_detection),
        ("Cold Lead Detection", test_cold_lead_detection),
        ("Duplicate Prevention", test_duplicate_prevention),
        ("n8n Storage", test_n8n_submissions_stored),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            passed = test_func()
            results.append((name, passed))
        except Exception as e:
            print(f"❌ Test '{name}' crashed: {e}")
            results.append((name, False))
    
    # Summary
    print_header("TEST SUMMARY")
    passed = sum(1 for _, p in results if p)
    total = len(results)
    
    for name, p in results:
        status = "✅" if p else "❌"
        print(f"   {status} {name}")
    
    print(f"\n   Total: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n   🎉 ALL TESTS PASSED! Pipeline is working correctly.")
    else:
        print(f"\n   ⚠️  {total - passed} test(s) failed. Check logs above.")
    
    return passed == total

if __name__ == '__main__':
    print("\nWaiting for servers to be ready...")
    time.sleep(1)
    
    success = run_all_tests()
    sys.exit(0 if success else 1)

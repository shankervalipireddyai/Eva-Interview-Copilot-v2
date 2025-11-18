#!/usr/bin/env python3
"""Test the /screenshot API endpoint"""
import requests
import json

def test_screenshot_endpoint():
    url = "http://127.0.0.1:8000/screenshot"
    headers = {
        'Authorization': 'Bearer local-secret'
    }
    
    print("="*60)
    print("TESTING /screenshot API ENDPOINT")
    print("="*60)
    print(f"URL: {url}")
    print(f"Method: POST")
    print(f"Authorization: Bearer local-secret")
    print("="*60)
    print("Sending request...")
    print("-"*60)
    
    try:
        response = requests.post(url, headers=headers, timeout=60)
        
        print(f"Response Status: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        print("-"*60)
        
        if response.status_code == 200:
            data = response.json()
            print("SUCCESS: Request completed!")
            print("="*60)
            print("Response JSON:")
            print(json.dumps(data, indent=2))
            print("="*60)
            
            if 'image_path' in data:
                import os
                img_path = data['image_path']
                print(f"Image path: {img_path}")
                print(f"Image exists: {os.path.exists(img_path)}")
                if os.path.exists(img_path):
                    file_size = os.path.getsize(img_path)
                    print(f"Image file size: {file_size} bytes ({file_size/1024:.2f} KB)")
        else:
            print(f"ERROR: Status {response.status_code}")
            print(f"Response: {response.text}")
            
    except requests.exceptions.Timeout:
        print("ERROR: Request timed out after 60 seconds")
        print("The backend may be hung or processing very slowly")
    except requests.exceptions.ConnectionError as e:
        print(f"ERROR: Could not connect to backend")
        print(f"Error: {e}")
        print("Make sure the backend server is running on port 8000")
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_screenshot_endpoint()


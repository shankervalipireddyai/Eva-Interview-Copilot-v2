#!/usr/bin/env python3
"""
Test script for ngrok setup and image URL functionality
"""
import os
import sys
import tempfile
import requests
from PIL import Image
import urllib.parse

# Add parent directory to path to import app
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_image_endpoint():
    """Test the /images endpoint locally"""
    print("="*60)
    print("TESTING /images ENDPOINT")
    print("="*60)
    
    # Create a test image
    test_img = Image.new('RGB', (100, 100), color='red')
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.png')
    temp_path = temp_file.name
    temp_file.close()
    test_img.save(temp_path)
    
    print(f"\n1. Created test image: {temp_path}")
    print(f"   File exists: {os.path.exists(temp_path)}")
    
    # Test URL encoding
    encoded_path = urllib.parse.quote(temp_path, safe='')
    local_url = f'http://127.0.0.1:8000/images/{encoded_path}'
    print(f"\n2. Generated image URL: {local_url}")
    
    # Test if backend is running
    try:
        health_response = requests.get('http://127.0.0.1:8000/health', timeout=2)
        print(f"\n3. Backend health check: {health_response.status_code}")
        if health_response.status_code == 200:
            print("   [OK] Backend is running")
        else:
            print("   [ERROR] Backend returned error")
            return False
    except requests.exceptions.ConnectionError:
        print("\n3. Backend health check: FAILED")
        print("   [ERROR] Backend is not running on port 8000")
        print("   Please start the backend server first")
        return False
    except Exception as e:
        print(f"\n3. Backend health check: ERROR - {e}")
        return False
    
    # Test /images endpoint
    try:
        print(f"\n4. Testing /images endpoint...")
        image_response = requests.get(local_url, timeout=5)
        print(f"   Status code: {image_response.status_code}")
        if image_response.status_code == 200:
            print(f"   [OK] Image served successfully")
            print(f"   Content-Type: {image_response.headers.get('Content-Type')}")
            print(f"   Content-Length: {len(image_response.content)} bytes")
            return True
        else:
            print(f"   [ERROR] Failed to serve image: {image_response.text}")
            return False
    except Exception as e:
        print(f"   [ERROR] Error accessing /images endpoint: {e}")
        return False
    finally:
        # Clean up
        if os.path.exists(temp_path):
            os.unlink(temp_path)

def test_url_generation():
    """Test URL generation with different LOCAL_HOST values"""
    print("\n" + "="*60)
    print("TESTING URL GENERATION")
    print("="*60)
    
    test_path = r"C:\Users\shank\AppData\Local\Temp\test.png"
    
    # Test with localhost
    os.environ['LOCAL_HOST'] = '127.0.0.1'
    os.environ['LOCAL_PORT'] = '8000'
    from app import LOCAL_HOST, LOCAL_PORT
    
    encoded_path = urllib.parse.quote(test_path, safe='')
    local_url = f'http://{LOCAL_HOST}:{LOCAL_PORT}/images/{encoded_path}'
    print(f"\n1. Local URL (127.0.0.1):")
    print(f"   {local_url}")
    print(f"   [WARNING] This won't work with OpenAI API (not publicly accessible)")
    
    # Test with ngrok (simulated)
    ngrok_host = 'abc123.ngrok.io'  # Example ngrok URL
    ngrok_url = f'https://{ngrok_host}/images/{encoded_path}'
    print(f"\n2. Ngrok URL (example):")
    print(f"   {ngrok_url}")
    print(f"   [OK] This would work with OpenAI API (publicly accessible)")
    
    return True

def print_ngrok_instructions():
    """Print instructions for setting up ngrok"""
    print("\n" + "="*60)
    print("NGROK SETUP INSTRUCTIONS")
    print("="*60)
    print("""
1. Install ngrok:
   - Download from: https://ngrok.com/download
   - Or use: winget install ngrok
   - Or use: choco install ngrok

2. Start ngrok tunnel:
   ngrok http 8000

3. Copy the forwarding URL (e.g., https://abc123.ngrok.io)

4. Set environment variable:
   $env:LOCAL_HOST = "abc123.ngrok.io"
   
   Or add to .env file:
   LOCAL_HOST=abc123.ngrok.io

5. Restart the backend server

6. Test the setup:
   python backend/test_ngrok_setup.py

Note: The ngrok URL will change each time you restart ngrok.
      Update LOCAL_HOST accordingly.
""")

def main():
    print("\n" + "="*60)
    print("NGROK SETUP TEST")
    print("="*60)
    
    # Test 1: Image endpoint
    endpoint_ok = test_image_endpoint()
    
    # Test 2: URL generation
    url_ok = test_url_generation()
    
    # Print instructions
    print_ngrok_instructions()
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    print(f"Image endpoint test: {'[PASSED]' if endpoint_ok else '[FAILED]'}")
    print(f"URL generation test: {'[PASSED]' if url_ok else '[FAILED]'}")
    
    if endpoint_ok and url_ok:
        print("\n[SUCCESS] All tests passed!")
        print("  Next step: Set up ngrok and configure LOCAL_HOST")
    else:
        print("\n[ERROR] Some tests failed")
        print("  Please fix the issues above before using ngrok")

if __name__ == '__main__':
    main()


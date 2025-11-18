"""
Test script to debug the screenshot → OCR → OpenAI flow
Run this to test each step individually
"""
import os
import sys
import requests
import json
from pathlib import Path

# Add parent directory to path to import app functions
sys.path.insert(0, str(Path(__file__).parent))

from app import do_capture, ocr_text, call_openai_sync
import asyncio

BASE_URL = "http://127.0.0.1:8000"
AUTH_HEADER = {"Authorization": "Bearer local-secret"}

def test_screenshot_capture():
    """Test Step 1: Screenshot Capture"""
    print("\n" + "="*60)
    print("TEST 1: Screenshot Capture")
    print("="*60)
    try:
        print("Calling do_capture()...")
        img_path = do_capture()
        print(f"SUCCESS: Screenshot captured successfully!")
        print(f"  Image path: {img_path}")
        
        # Check if file exists
        if os.path.exists(img_path):
            file_size = os.path.getsize(img_path)
            print(f"  File exists: Yes")
            print(f"  File size: {file_size} bytes")
            return img_path
        else:
            print(f"  ERROR: File does not exist!")
            return None
    except Exception as e:
        print(f"  ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

def test_ocr_extraction(img_path):
    """Test Step 2: OCR Text Extraction"""
    print("\n" + "="*60)
    print("TEST 2: OCR Text Extraction")
    print("="*60)
    if not img_path:
        print("  SKIPPED: No image path provided")
        return None
    
    try:
        print(f"Extracting text from: {img_path}")
        text = ocr_text(img_path)
        print(f"SUCCESS: OCR extraction successful!")
        print(f"  Text length: {len(text)} characters")
        print(f"  First 200 chars: {text[:200]}...")
        if len(text.strip()) == 0:
            print("  WARNING: Extracted text is empty!")
        return text
    except Exception as e:
        print(f"  ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

async def test_openai_integration(ocr_text_result):
    """Test Step 3: OpenAI Integration"""
    print("\n" + "="*60)
    print("TEST 3: OpenAI Integration")
    print("="*60)
    
    # Check if API key is set
    api_key = os.environ.get('OPENAI_API_KEY')
    if not api_key:
        print("  WARNING: OPENAI_API_KEY not set")
        print("  This test will return a stub response")
    else:
        print(f"  API Key found: {api_key[:10]}...")
    
    try:
        prompt = f"Based on the following text extracted from a screenshot:\n\n{ocr_text_result[:500]}\n\nSuggest a coding interview idea (problem statement + constraints + difficulty)."
        print(f"  Sending prompt to OpenAI...")
        print(f"  Prompt length: {len(prompt)} characters")
        
        result = await call_openai_sync(prompt)
        print(f"SUCCESS: OpenAI call successful!")
        if 'error' in result:
            print(f"  WARNING: {result['error']}")
        else:
            print(f"  Response length: {len(result.get('text', ''))} characters")
            print(f"  First 200 chars: {result.get('text', '')[:200]}...")
        return result
    except Exception as e:
        print(f"  ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

def test_capture_endpoint():
    """Test /capture endpoint"""
    print("\n" + "="*60)
    print("TEST 4: /capture Endpoint")
    print("="*60)
    try:
        print("Calling POST /capture...")
        response = requests.post(
            f"{BASE_URL}/capture",
            headers=AUTH_HEADER,
            timeout=30
        )
        print(f"  Status code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"SUCCESS: Endpoint call successful!")
            print(f"  Response keys: {list(data.keys())}")
            if 'image_path' in data:
                print(f"  Image path: {data['image_path']}")
            if 'text' in data:
                text = data['text']
                print(f"  OCR text length: {len(text)} characters")
                print(f"  First 200 chars: {text[:200]}...")
            return data
        else:
            print(f"  ✗ ERROR: {response.status_code} - {response.text}")
            return None
    except requests.exceptions.ConnectionError:
        print(f"  ✗ ERROR: Cannot connect to {BASE_URL}")
        print(f"  Make sure the backend server is running!")
        return None
    except Exception as e:
        print(f"  ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

def test_idea_endpoint():
    """Test /idea endpoint"""
    print("\n" + "="*60)
    print("TEST 5: /idea Endpoint (Full Flow)")
    print("="*60)
    try:
        print("Calling POST /idea...")
        response = requests.post(
            f"{BASE_URL}/idea",
            headers=AUTH_HEADER,
            timeout=60  # Longer timeout for OpenAI
        )
        print(f"  Status code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"SUCCESS: Endpoint call successful!")
            print(f"  Response keys: {list(data.keys())}")
            if 'text' in data:
                text = data['text']
                print(f"  OpenAI response length: {len(text)} characters")
                print(f"  First 300 chars: {text[:300]}...")
            if 'error' in data:
                print(f"  WARNING: {data['error']}")
            return data
        else:
            print(f"  ✗ ERROR: {response.status_code} - {response.text}")
            return None
    except requests.exceptions.ConnectionError:
        print(f"  ✗ ERROR: Cannot connect to {BASE_URL}")
        print(f"  Make sure the backend server is running!")
        return None
    except Exception as e:
        print(f"  ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

async def run_all_tests():
    """Run all tests in sequence"""
    print("\n" + "="*60)
    print("DEBUGGING SCREENSHOT -> OCR -> OPENAI FLOW")
    print("="*60)
    
    results = {}
    
    # Test 1: Screenshot Capture
    img_path = test_screenshot_capture()
    results['screenshot'] = img_path is not None
    
    # Test 2: OCR Extraction
    ocr_result = test_ocr_extraction(img_path)
    results['ocr'] = ocr_result is not None and len(ocr_result.strip()) > 0
    
    # Test 3: OpenAI Integration
    if ocr_result:
        openai_result = await test_openai_integration(ocr_result)
        results['openai'] = openai_result is not None and 'error' not in openai_result
    else:
        print("\nWARNING: Skipping OpenAI test - OCR failed")
        results['openai'] = False
    
    # Test 4: /capture Endpoint
    capture_result = test_capture_endpoint()
    results['capture_endpoint'] = capture_result is not None
    
    # Test 5: /idea Endpoint (Full Flow)
    idea_result = test_idea_endpoint()
    results['idea_endpoint'] = idea_result is not None
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    for test_name, passed in results.items():
        status = "PASS" if passed else "FAIL"
        print(f"  {test_name:20s} {status}")
    
    all_passed = all(results.values())
    print("\n" + "="*60)
    if all_passed:
        print("SUCCESS: ALL TESTS PASSED!")
    else:
        print("FAILED: SOME TESTS FAILED - Check errors above")
    print("="*60)

if __name__ == "__main__":
    # Check if server is running
    try:
        response = requests.get(f"{BASE_URL}/docs", timeout=2)
        print("SUCCESS: Backend server is running")
    except:
        print("WARNING: Backend server might not be running")
        print("  Start it with: uvicorn app:app --reload --host 127.0.0.1 --port 8000")
        print()
    
    # Run tests
    asyncio.run(run_all_tests())


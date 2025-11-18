# Debug and Test Guide

This guide explains how to debug and test the screenshot → OCR → OpenAI flow.

## Files Created

1. **`test_flow.py`** - Comprehensive test script that tests each step
2. **`app.py`** - Updated with debug logging throughout

## How to Run Tests

### Prerequisites
1. Make sure the backend server is running:
   ```bash
   cd backend
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   uvicorn app:app --reload --host 127.0.0.1 --port 8000
   ```

2. Install test dependencies (if not already installed):
   ```bash
   pip install requests
   ```

### Run the Test Script

```bash
cd backend
python test_flow.py
```

## What the Tests Do

The test script runs 5 tests:

1. **TEST 1: Screenshot Capture**
   - Tests `do_capture()` function directly
   - Verifies screenshot is saved to disk
   - Checks file exists and has content

2. **TEST 2: OCR Text Extraction**
   - Tests `ocr_text()` function
   - Extracts text from the captured screenshot
   - Shows extracted text preview

3. **TEST 3: OpenAI Integration**
   - Tests `call_openai_sync()` function
   - Sends OCR text to OpenAI
   - Shows response preview

4. **TEST 4: /capture Endpoint**
   - Tests the full `/capture` API endpoint
   - Verifies screenshot + OCR flow via HTTP

5. **TEST 5: /idea Endpoint (Full Flow)**
   - Tests the complete flow: Screenshot → OCR → OpenAI
   - Verifies the entire pipeline works end-to-end

## Debug Logging

All functions now have `[DEBUG]` logging that shows:
- When each step starts
- Progress information
- Error messages with full tracebacks
- Data previews (first 100-200 chars)

### View Debug Logs

When the backend server is running, you'll see debug output in the terminal:

```
[DEBUG] /idea endpoint - Request received
[DEBUG] /idea endpoint - Step 1: Capturing screenshot...
[DEBUG] do_capture() - Starting screenshot capture...
[DEBUG] do_capture() - Temp file created: C:\Users\...\tmpXXXXXX.png
[DEBUG] do_capture() - Capturing monitor: {'top': 0, 'left': 0, ...}
[DEBUG] do_capture() - Screenshot grabbed, size: (1920, 1080)
[DEBUG] do_capture() - Screenshot saved to: C:\Users\...\tmpXXXXXX.png
[DEBUG] /idea endpoint - Step 2: Extracting text with OCR...
[DEBUG] ocr_text() - Starting OCR for: C:\Users\...\tmpXXXXXX.png
[DEBUG] ocr_text() - Opening image...
[DEBUG] ocr_text() - Image opened, size: (1920, 1080)
[DEBUG] ocr_text() - Running pytesseract...
[DEBUG] ocr_text() - OCR complete, extracted 1234 characters
[DEBUG] ocr_text() - First 100 chars: Some text from screenshot...
[DEBUG] /idea endpoint - Step 3: Preparing prompt for OpenAI...
[DEBUG] /idea endpoint - Prompt prepared, length: 1500 characters
[DEBUG] /idea endpoint - Step 4: Calling OpenAI...
[DEBUG] call_openai_sync() - Starting OpenAI call...
[DEBUG] call_openai_sync() - Prompt length: 1500 characters
[DEBUG] call_openai_sync() - Setting API key...
[DEBUG] call_openai_sync() - Calling OpenAI API (model: gpt-4o)...
[DEBUG] call_openai_sync() - OpenAI response received, length: 500 characters
[DEBUG] /idea endpoint - Response received: ['text']
```

## Troubleshooting

### Test 1 Fails (Screenshot Capture)
- Check if `mss` library is installed: `pip install mss pillow`
- Verify you have a display/monitor connected
- Check file permissions in temp directory

### Test 2 Fails (OCR)
- Check if `pytesseract` is installed: `pip install pytesseract`
- Verify Tesseract OCR is installed on your system:
  - Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki
  - Add to PATH or set `TESSDATA_PREFIX` environment variable
- Check if image file exists and is readable

### Test 3 Fails (OpenAI)
- Verify `OPENAI_API_KEY` environment variable is set:
  ```bash
  # Windows PowerShell
  $env:OPENAI_API_KEY="your-api-key-here"
  
  # Windows CMD
  set OPENAI_API_KEY=your-api-key-here
  
  # Linux/Mac
  export OPENAI_API_KEY="your-api-key-here"
  ```
- Check if `openai` library is installed: `pip install openai`
- Verify API key is valid and has credits

### Test 4/5 Fails (Endpoints)
- Make sure backend server is running on port 8000
- Check if server is accessible: `curl http://127.0.0.1:8000/docs`
- Verify authorization token matches: `Bearer local-secret`

## Manual Testing

You can also test endpoints manually:

### Test /capture endpoint:
```bash
curl -X POST http://127.0.0.1:8000/capture \
  -H "Authorization: Bearer local-secret"
```

### Test /idea endpoint:
```bash
curl -X POST http://127.0.0.1:8000/idea \
  -H "Authorization: Bearer local-secret"
```

### Test /screenshot endpoint:
```bash
curl -X POST http://127.0.0.1:8000/screenshot \
  -H "Authorization: Bearer local-secret"
```

## Expected Output

When everything works, you should see:
```
✓ ALL TESTS PASSED!
```

If something fails, the test will show:
```
✗ SOME TESTS FAILED - Check errors above
```

And detailed error messages will help identify the issue.


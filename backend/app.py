import os, tempfile, subprocess, sys, json
import time

# Load .env file before anything else
from dotenv import load_dotenv

# Try to load .env from backend directory first, then root directory
# Load both files, with backend/.env taking precedence (loaded last)
backend_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.dirname(backend_dir)
env_paths = [
    os.path.join(root_dir, '.env'),     # root/.env (loaded first)
    os.path.join(backend_dir, '.env'),  # backend/.env (loaded second, takes precedence)
]

env_loaded = False
for env_path in env_paths:
    if os.path.exists(env_path):
        # Load with override=True so backend/.env (loaded last) takes precedence over root/.env
        load_dotenv(env_path, override=True)
        print(f"[ENV] Loaded .env file from: {env_path}", flush=True)
        env_loaded = True
    else:
        print(f"[ENV] .env file not found at: {env_path}", flush=True)

if not env_loaded:
    print("[ENV] No .env file found, using system environment variables", flush=True)
else:
    # Log what environment variables were loaded (without showing values)
    print("[ENV] Checking loaded environment variables...", flush=True)
    important_vars = ['OPENAI_API_KEY', 'LOCAL_HOST', 'LOCAL_PORT', 'ASSISTANT_TOKEN']
    for var in important_vars:
        value = os.environ.get(var)
        if value:
            # Show first few chars and length for security
            masked = value[:7] + '...' if len(value) > 7 else '***'
            print(f"[ENV] {var} = {masked} (length: {len(value)})", flush=True)
        else:
            print(f"[ENV] {var} = NOT SET", flush=True)

# Print immediately when module loads
sys.stdout.flush()
print("\n" + "="*60, flush=True)
print("APP.PY MODULE LOADING", flush=True)
print(f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}", flush=True)
print("Starting imports...", flush=True)
sys.stdout.flush()

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
from mss import mss
from PIL import Image
from contextlib import asynccontextmanager

print("Imports complete", flush=True)
sys.stdout.flush()

# Add startup logging - use lifespan for better debugging
print("Creating lifespan function...", flush=True)
sys.stdout.flush()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    import sys
    import time
    sys.stdout.flush()
    print("\n" + "="*60, flush=True)
    print("FASTAPI LIFESPAN STARTUP - ENTERED", flush=True)
    print(f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}", flush=True)
    print("FastAPI app is starting...", flush=True)
    sys.stdout.flush()
    
    # Don't await anything - just yield immediately
    print("FastAPI app startup complete - ready to receive requests", flush=True)
    print("Yielding control to FastAPI...", flush=True)
    
    # Log all registered routes for debugging
    print("\n" + "-"*60, flush=True)
    print("REGISTERED ROUTES:", flush=True)
    print("-"*60, flush=True)
    for route in app.routes:
        if hasattr(route, 'methods') and hasattr(route, 'path'):
            methods = ', '.join(sorted(route.methods))
            print(f"  {methods:20} {route.path}", flush=True)
    print("-"*60 + "\n", flush=True)
    sys.stdout.flush()
    
    yield  # App is running
    
    # Shutdown
    print("\n" + "="*60, flush=True)
    print("FASTAPI LIFESPAN SHUTDOWN", flush=True)
    print("="*60 + "\n", flush=True)
    sys.stdout.flush()

print("Creating FastAPI app with lifespan...", flush=True)
sys.stdout.flush()

app = FastAPI(lifespan=lifespan)

print("FastAPI app created", flush=True)
print(f"FastAPI app object: {app}", flush=True)
print(f"FastAPI app routes count (before routes defined): {len(app.routes)}", flush=True)
sys.stdout.flush()

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add middleware to log all incoming requests
@app.middleware("http")
async def log_requests(request, call_next):
    import sys
    import time
    sys.stdout.flush()
    start_time = time.time()
    print(f"\n[REQUEST] {request.method} {request.url.path} - Received at {time.strftime('%H:%M:%S')}", flush=True)
    print(f"[REQUEST] Client: {request.client.host if request.client else 'unknown'}", flush=True)
    print(f"[REQUEST] Headers: {dict(request.headers)}", flush=True)
    sys.stdout.flush()
    
    try:
        response = await call_next(request)
        process_time = time.time() - start_time
        print(f"[REQUEST] {request.method} {request.url.path} - Completed in {process_time:.3f}s - Status: {response.status_code}", flush=True)
        sys.stdout.flush()
        return response
    except Exception as e:
        process_time = time.time() - start_time
        print(f"[REQUEST] {request.method} {request.url.path} - ERROR after {process_time:.3f}s: {e}", flush=True)
        import traceback
        traceback.print_exc()
        sys.stdout.flush()
        raise

LOCAL_TOKEN = os.environ.get('ASSISTANT_TOKEN', 'local-secret')
LOCAL_HOST = os.environ.get('LOCAL_HOST', '127.0.0.1')
LOCAL_PORT = int(os.environ.get('LOCAL_PORT', '8000'))

# Endpoint to serve images via HTTP for GPT-4o vision API
@app.get('/images/{file_path:path}')
async def serve_image(file_path: str):
    """Serve image files via HTTP for GPT-4o vision API
    
    Note: OpenAI vision API requires publicly accessible URLs (http/https).
    Local URLs (127.0.0.1 or localhost) won't work with OpenAI API.
    For local development, use ngrok or similar tunneling service.
    """
    import urllib.parse
    sys.stdout.flush()
    
    # Decode URL-encoded path
    decoded_path = urllib.parse.unquote(file_path)
    
    # Security: Only allow absolute paths (Windows: C:\, Unix: /)
    if not os.path.isabs(decoded_path):
        print(f"[ENDPOINT] /images - ERROR: Invalid path (not absolute): {decoded_path}", flush=True)
        raise HTTPException(status_code=400, detail='Invalid path: must be absolute')
    
    # Check if file exists
    if not os.path.exists(decoded_path):
        print(f"[ENDPOINT] /images - ERROR: Image not found: {decoded_path}", flush=True)
        raise HTTPException(status_code=404, detail=f'Image not found: {decoded_path}')
    
    # Determine MIME type
    ext = os.path.splitext(decoded_path)[1].lower()
    media_type = 'image/png' if ext == '.png' else 'image/jpeg' if ext in ['.jpg', '.jpeg'] else 'application/octet-stream'
    
    print(f"[ENDPOINT] /images - Serving image: {decoded_path} (MIME: {media_type})", flush=True)
    return FileResponse(decoded_path, media_type=media_type)

class CaptureRequest(BaseModel):
    region: Optional[dict] = None

class OCRTextRequest(BaseModel):
    ocr_text: Optional[str] = None

def do_capture():
    """Capture screenshot of the primary monitor"""
    print("[DEBUG] do_capture() - Starting screenshot capture...", flush=True)
    temp = tempfile.NamedTemporaryFile(delete=False, suffix='.png')
    img_path = temp.name
    temp.close()
    print(f"[DEBUG] do_capture() - Temp file created: {img_path}", flush=True)
    print(f"[DEBUG] do_capture() - Image path (absolute): {os.path.abspath(img_path)}", flush=True)
    
    try:
        with mss() as sct:
            monitor = sct.monitors[1]
            print(f"[DEBUG] do_capture() - Capturing monitor: {monitor}", flush=True)
            sct_img = sct.grab(monitor)
            print(f"[DEBUG] do_capture() - Screenshot grabbed, size: {sct_img.size}", flush=True)
            img = Image.frombytes('RGB', sct_img.size, sct_img.rgb)
            img.save(img_path)
            file_size = os.path.getsize(img_path)
            print(f"[DEBUG] do_capture() - Screenshot saved to: {img_path}", flush=True)
            print(f"[DEBUG] do_capture() - Image path: {img_path}", flush=True)
            print(f"[DEBUG] do_capture() - Image size: {file_size} bytes ({file_size/1024:.2f} KB)", flush=True)
            print(f"[DEBUG] do_capture() - Image dimensions: {img.size[0]}x{img.size[1]}", flush=True)
        return img_path
    except Exception as e:
        print(f"[DEBUG] do_capture() - ERROR: {str(e)}", flush=True)
        raise

# Global PaddleOCR instance (initialized on first use)
_paddle_ocr = None

def _get_paddle_ocr():
    """Get or create PaddleOCR instance (singleton pattern)"""
    global _paddle_ocr
    if _paddle_ocr is None:
        print("[DEBUG] ocr_text() - Initializing PaddleOCR...", flush=True)
        try:
            from paddleocr import PaddleOCR
            # Initialize PaddleOCR - basic initialization
            # PaddleOCR will auto-detect GPU if available
            _paddle_ocr = PaddleOCR(lang='en')
            print("[DEBUG] ocr_text() - PaddleOCR initialized successfully", flush=True)
        except Exception as e:
            print(f"[DEBUG] ocr_text() - Failed to initialize PaddleOCR: {e}", flush=True)
            raise
    return _paddle_ocr

def ocr_text(path):
    """Extract text from image using PaddleOCR"""
    print(f"[DEBUG] ocr_text() - Starting OCR for: {path}", flush=True)
    try:
        from paddleocr import PaddleOCR
        
        print(f"[DEBUG] ocr_text() - Opening image...", flush=True)
        img = Image.open(path)
        print(f"[DEBUG] ocr_text() - Image opened, size: {img.size}", flush=True)
        
        # Optimize OCR: resize large images to speed up processing
        max_size = 1920  # Max width or height
        if img.size[0] > max_size or img.size[1] > max_size:
            print(f"[DEBUG] ocr_text() - Resizing large image from {img.size} for faster OCR...", flush=True)
            ratio = min(max_size / img.size[0], max_size / img.size[1])
            new_size = (int(img.size[0] * ratio), int(img.size[1] * ratio))
            img = img.resize(new_size, Image.Resampling.LANCZOS)
            # Save resized image to temp file for PaddleOCR
            temp_resized = tempfile.NamedTemporaryFile(delete=False, suffix='.png')
            temp_resized_path = temp_resized.name
            temp_resized.close()
            img.save(temp_resized_path)
            ocr_path = temp_resized_path
            print(f"[DEBUG] ocr_text() - Resized to {img.size}, saved to {ocr_path}", flush=True)
        else:
            ocr_path = path
        
        # Run OCR without timeout - let it take as long as needed
        import time
        ocr_start_time = time.time()
        print(f"[DEBUG] ocr_text() - Getting PaddleOCR instance...", flush=True)
        ocr = _get_paddle_ocr()
        print(f"[DEBUG] ocr_text() - Starting OCR processing on {ocr_path}...", flush=True)
        print(f"[DEBUG] ocr_text() - OCR start time: {time.strftime('%H:%M:%S', time.localtime(ocr_start_time))}", flush=True)
        
        # PaddleOCR returns list of tuples: [(bbox, text, confidence), ...]
        result = ocr.ocr(ocr_path)
        
        ocr_end_time = time.time()
        ocr_duration = ocr_end_time - ocr_start_time
        print(f"[DEBUG] ocr_text() - OCR processing completed", flush=True)
        print(f"[DEBUG] ocr_text() - OCR duration: {ocr_duration:.2f} seconds ({ocr_duration*1000:.0f}ms)", flush=True)
        
        # Extract text from PaddleOCR result
        text = ""
        if result and result[0]:
            # result is a list of lists, first element contains the OCR results
            lines = []
            for line in result[0]:
                if line and len(line) >= 2:
                    # line format: [bbox, (text, confidence)]
                    detected_text = line[1][0] if isinstance(line[1], tuple) else line[1]
                    lines.append(detected_text)
            text = '\n'.join(lines)
        
        # Clean up resized temp file if created
        if ocr_path != path and os.path.exists(ocr_path):
            try:
                os.unlink(ocr_path)
            except:
                pass
        
        text_length = len(text)
        print(f"[DEBUG] ocr_text() - OCR complete, extracted {text_length} characters", flush=True)
        if text_length == 0:
            print(f"[DEBUG] ocr_text() - WARNING: No text extracted!", flush=True)
        else:
            print(f"[DEBUG] ocr_text() - First 100 chars: {text[:100]}...", flush=True)
        return text
    except Exception as e:
        error_msg = f'OCR unavailable: {e} (image saved to {path})'
        print(f"[DEBUG] ocr_text() - ERROR: {error_msg}", flush=True)
        import traceback
        traceback.print_exc()
        return error_msg

@app.post('/capture')
async def capture(authorization: str = Header(None)):
    import sys
    import time
    import asyncio
    sys.stdout.flush()  # Force flush output
    
    print("\n" + "="*60, flush=True)
    print("API: /capture - OCR REQUEST", flush=True)
    print("="*60, flush=True)
    print("[ENDPOINT] /capture - Request received", flush=True)
    
    if authorization != f'Bearer {LOCAL_TOKEN}':
        print("[ENDPOINT] /capture - Authorization failed", flush=True)
        raise HTTPException(status_code=403, detail='forbidden')
    
    print("[ENDPOINT] /capture - Authorization OK, starting capture...", flush=True)
    sys.stdout.flush()
    
    total_start_time = time.time()
    
    try:
        img = do_capture()
        print(f"[ENDPOINT] /capture - Screenshot captured, image path: {img}", flush=True)
        print(f"[ENDPOINT] /capture - Image path (absolute): {os.path.abspath(img)}", flush=True)
        
        # Print detailed image info
        print("-"*60, flush=True)
        print("IMAGE INFORMATION", flush=True)
        print("-"*60, flush=True)
        print(f"Image path: {img}", flush=True)
        print(f"Image exists: {os.path.exists(img)}", flush=True)
        if os.path.exists(img):
            file_size = os.path.getsize(img)
            print(f"Image file size: {file_size} bytes ({file_size/1024:.2f} KB)", flush=True)
            # Image is already imported at top of file
            with Image.open(img) as im:
                print(f"Image dimensions: {im.size[0]}x{im.size[1]}", flush=True)
        print("-"*60, flush=True)
        print("Starting OCR...", flush=True)
        print("-"*60, flush=True)
        sys.stdout.flush()
        
        # Run OCR in background to avoid blocking
        loop = asyncio.get_event_loop()
        ocr_start_time = time.time()
        text = await loop.run_in_executor(None, ocr_text, img)
        ocr_end_time = time.time()
        ocr_duration = ocr_end_time - ocr_start_time
        
        print("-"*60, flush=True)
        print("OCR COMPLETE", flush=True)
        print(f"OCR Duration: {ocr_duration:.2f} seconds ({ocr_duration*1000:.0f}ms)", flush=True)
        print("="*60, flush=True)
        print(f"Extracted text length: {len(text)} characters", flush=True)
        if text:
            print("-"*60, flush=True)
            print("EXTRACTED TEXT:", flush=True)
            print("-"*60, flush=True)
            # Show first 500 chars or full text if shorter
            preview = text[:500] if len(text) > 500 else text
            print(preview, flush=True)
            if len(text) > 500:
                print(f"... (truncated, {len(text) - 500} more characters)", flush=True)
            print("-"*60, flush=True)
        
        total_duration = time.time() - total_start_time
        print(f"[ENDPOINT] /capture - Total duration: {total_duration:.2f} seconds ({total_duration*1000:.0f}ms)", flush=True)
        print("[ENDPOINT] /capture - Returning response...", flush=True)
        print(f"[ENDPOINT] /capture - Returning image_path: {img}", flush=True)
        print("="*60 + "\n", flush=True)
        sys.stdout.flush()
        
        return { 'text': text, 'image_path': img }
    except Exception as e:
        print(f"[ENDPOINT] /capture - ERROR: {e}", flush=True)
        import traceback
        traceback.print_exc()
        sys.stdout.flush()
        raise

@app.post('/screenshot')
async def screenshot(authorization: str = Header(None)):
    import sys
    import time
    import asyncio
    sys.stdout.flush()
    
    print("\n" + "="*60, flush=True)
    print("API: /screenshot - SCREENSHOT REQUEST (NO OCR)", flush=True)
    print("="*60, flush=True)
    print("[ENDPOINT] /screenshot - Request received", flush=True)
    sys.stdout.flush()
    
    if authorization != f'Bearer {LOCAL_TOKEN}':
        print("[ENDPOINT] /screenshot - Authorization failed", flush=True)
        sys.stdout.flush()
        raise HTTPException(status_code=403, detail='forbidden')
    
    print("[ENDPOINT] /screenshot - Authorization OK, capturing...", flush=True)
    sys.stdout.flush()
    
    total_start_time = time.time()
    
    try:
        # Run screenshot capture in executor - no timeout
        loop = asyncio.get_event_loop()
        capture_start_time = time.time()
        print("[ENDPOINT] /screenshot - Running capture in executor (no timeout)...", flush=True)
        sys.stdout.flush()
        
        img = await loop.run_in_executor(None, do_capture)
        
        capture_duration = time.time() - capture_start_time
        print(f"[ENDPOINT] /screenshot - Screenshot captured: {img}", flush=True)
        
        # Print detailed image info
        print("-"*60, flush=True)
        print("IMAGE INFORMATION", flush=True)
        print("-"*60, flush=True)
        print(f"Image path: {img}", flush=True)
        print(f"Image exists: {os.path.exists(img)}", flush=True)
        if os.path.exists(img):
            file_size = os.path.getsize(img)
            print(f"Image file size: {file_size} bytes ({file_size/1024:.2f} KB)", flush=True)
            with Image.open(img) as im:
                print(f"Image dimensions: {im.size[0]}x{im.size[1]}", flush=True)
        print(f"Capture duration: {capture_duration:.2f} seconds ({capture_duration*1000:.0f}ms)", flush=True)
        print("-"*60, flush=True)
        sys.stdout.flush()
        
        result = { 'image_path': img }
        total_duration = time.time() - total_start_time
        print(f"[ENDPOINT] /screenshot - Total duration: {total_duration:.2f} seconds ({total_duration*1000:.0f}ms)", flush=True)
        print(f"[ENDPOINT] /screenshot - Returning response with image_path: {img}", flush=True)
        print("="*60 + "\n", flush=True)
        sys.stdout.flush()
        return result
    except HTTPException:
        raise
    except Exception as e:
        print(f"[ENDPOINT] /screenshot - ERROR: {e}", flush=True)
        import traceback
        traceback.print_exc()
        sys.stdout.flush()
        raise

@app.get('/health')
async def health():
    """Simple health check endpoint"""
    import sys
    sys.stdout.flush()
    print("[ENDPOINT] /health - Request received", flush=True)
    sys.stdout.flush()
    result = { 'status': 'ok', 'message': 'Backend is running' }
    print(f"[ENDPOINT] /health - Returning: {result}", flush=True)
    sys.stdout.flush()
    return result

@app.get('/test')
async def test():
    """Simple test endpoint to verify backend is responsive"""
    import sys
    import time
    sys.stdout.flush()
    print("\n" + "="*60, flush=True)
    print("[ENDPOINT] /test - Request received", flush=True)
    # Also return all registered routes for debugging
    routes_info = []
    for route in app.routes:
        if hasattr(route, 'methods') and hasattr(route, 'path'):
            methods = ', '.join(sorted(route.methods))
            routes_info.append(f"{methods} {route.path}")
    print(f"[ENDPOINT] /test - Registered routes: {routes_info}", flush=True)
    print(f"[ENDPOINT] /test - Time: {time.strftime('%H:%M:%S')}", flush=True)
    result = { 'test': 'ok', 'message': 'Backend is responsive', 'time': time.time() }
    print(f"[ENDPOINT] /test - Returning: {result}", flush=True)
    print("="*60 + "\n", flush=True)
    sys.stdout.flush()
    return result

# Import prompts
try:
    # Try relative import first (if running as module)
    from .prompts import (
        IDEA_PROMPT, CODE_PROMPT, WALKTHROUGH_PROMPT, TESTS_PROMPT,
        IDEA_SYSTEM_PROMPT, CODE_SYSTEM_PROMPT, WALKTHROUGH_SYSTEM_PROMPT, TESTS_SYSTEM_PROMPT
    )
except ImportError:
    # Fall back to absolute import (if running as script)
    from prompts import (
        IDEA_PROMPT, CODE_PROMPT, WALKTHROUGH_PROMPT, TESTS_PROMPT,
        IDEA_SYSTEM_PROMPT, CODE_SYSTEM_PROMPT, WALKTHROUGH_SYSTEM_PROMPT, TESTS_SYSTEM_PROMPT
    )

# OpenAI integration endpoints (scaffold). See docs: https://platform.openai.com/docs/models/gpt-4o
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
if OPENAI_API_KEY:
    print(f"[ENV] OPENAI_API_KEY loaded (length: {len(OPENAI_API_KEY)} chars, starts with: {OPENAI_API_KEY[:7]}...)", flush=True)
else:
    print("[ENV] WARNING: OPENAI_API_KEY not found in environment variables or .env file", flush=True)

async def call_openai_sync(prompt, system='You are a helpful assistant.', image_path=None):
    """Call OpenAI API with prompt and optionally an image (for vision API)"""
    import sys
    import urllib.parse
    sys.stdout.flush()
    print(f"[DEBUG] call_openai_sync() - Starting OpenAI call...", flush=True)
    print(f"[DEBUG] call_openai_sync() - Prompt length: {len(prompt)} characters", flush=True)
    print(f"[DEBUG] call_openai_sync() - Image path: {image_path if image_path else 'None (text-only)'}", flush=True)
    
    # Try to get API key from module variable first, then from environment (in case .env was loaded later)
    api_key = OPENAI_API_KEY or os.environ.get('OPENAI_API_KEY')
    
    if not api_key:
        error_msg = 'OPENAI_API_KEY not set. Please set the OPENAI_API_KEY environment variable or add it to your .env file.'
        print(f"[DEBUG] call_openai_sync() - ERROR: {error_msg}", flush=True)
        print(f"[DEBUG] call_openai_sync() - Module-level OPENAI_API_KEY: {OPENAI_API_KEY[:7] + '...' if OPENAI_API_KEY else 'None'}", flush=True)
        print(f"[DEBUG] call_openai_sync() - Environment OPENAI_API_KEY: {os.environ.get('OPENAI_API_KEY', 'None')[:7] + '...' if os.environ.get('OPENAI_API_KEY') else 'None'}", flush=True)
        sys.stdout.flush()
        return { 'error': error_msg, 'prompt': prompt }
    
    try:
        from openai import OpenAI
        print(f"[DEBUG] call_openai_sync() - Creating OpenAI client...", flush=True)
        client = OpenAI(api_key=api_key)
        print(f"[DEBUG] call_openai_sync() - Calling OpenAI API (model: gpt-4o)...", flush=True)
        sys.stdout.flush()
        
        # Prepare messages
        messages = [{'role': 'system', 'content': system}]
        
        if image_path and os.path.exists(image_path):
            # Try URL first, fall back to base64 if it fails
            use_base64 = False
            image_url = None
            
            # Try URL approach first (if not localhost)
            if LOCAL_HOST not in ['127.0.0.1', 'localhost', '0.0.0.0']:
                print(f"[DEBUG] call_openai_sync() - Attempting URL approach...", flush=True)
                
                # URL-encode the file path for the /images endpoint
                encoded_path = urllib.parse.quote(image_path, safe='')
                
                # Determine protocol and port based on LOCAL_HOST
                # If LOCAL_HOST contains 'ngrok' or is not localhost/127.0.0.1, use https and no port
                # Otherwise, use http with the port
                if 'ngrok' in LOCAL_HOST.lower() or LOCAL_HOST not in ['127.0.0.1', 'localhost', '0.0.0.0']:
                    # Using ngrok or remote host - use https and no port (ngrok handles port forwarding)
                    image_url = f'https://{LOCAL_HOST}/images/{encoded_path}'
                    protocol = 'https'
                    port_info = ' (ngrok/remote)'
                else:
                    # Remote host - use http with port
                    image_url = f'http://{LOCAL_HOST}:{LOCAL_PORT}/images/{encoded_path}'
                    protocol = 'http'
                    port_info = f':{LOCAL_PORT}'
                
                print(f"[DEBUG] call_openai_sync() - Image URL: {image_url}", flush=True)
                print(f"[DEBUG] call_openai_sync() - Protocol: {protocol}{port_info}", flush=True)
            else:
                # Localhost - skip URL approach, use base64 directly
                use_base64 = True
                print(f"[DEBUG] call_openai_sync() - Using localhost, will use base64 encoding", flush=True)
            
            # Try URL approach first (if we have a URL)
            if image_url:
                try:
                    messages_with_url = [{'role': 'system', 'content': system}]
                    messages_with_url.append({
                        'role': 'user',
                        'content': [
                            {'type': 'text', 'text': prompt},
                            {
                                'type': 'image_url',
                                'image_url': {
                                    'url': image_url
                                }
                            }
                        ]
                    })
                    
                    response = client.chat.completions.create(
                        model='gpt-4o',
                        messages=messages_with_url,
                        max_tokens=2000
                    )
                    
                    text = response.choices[0].message.content
                    
                    # Check for OpenAI content policy errors
                    if text and ("unable to assist" in text.lower() or "content policy" in text.lower() or "cannot process" in text.lower()):
                        error_msg = f"OpenAI content policy: {text[:200]}"
                        print(f"[DEBUG] call_openai_sync() - Content policy error detected: {text[:200]}...", flush=True)
                        sys.stdout.flush()
                        return { 'error': error_msg, 'text': text }
                    
                    print(f"[DEBUG] call_openai_sync() - OpenAI response received via URL, length: {len(text)} characters", flush=True)
                    print(f"[DEBUG] call_openai_sync() - First 200 chars: {text[:200]}...", flush=True)
                    sys.stdout.flush()
                    return { 'text': text }
                except Exception as url_error:
                    error_str = str(url_error)
                    # Check if error is related to invalid image URL or timeout
                    if 'invalid_image_url' in error_str.lower() or 'timeout' in error_str.lower() or '400' in error_str:
                        print(f"[DEBUG] call_openai_sync() - URL approach failed: {error_str}", flush=True)
                        print(f"[DEBUG] call_openai_sync() - Falling back to base64 encoding...", flush=True)
                        use_base64 = True
                    else:
                        # Other error - re-raise it
                        raise
            
            # Use base64 encoding (fallback or for localhost)
            if use_base64:
                print(f"[DEBUG] call_openai_sync() - Using base64 encoding...", flush=True)
                import base64 as base64_module
                
                # Read image and encode as base64
                with open(image_path, 'rb') as img_file:
                    image_data = img_file.read()
                    base64_image = base64_module.b64encode(image_data).decode('utf-8')
                
                # Determine image format for MIME type
                ext = os.path.splitext(image_path)[1].lower()
                if ext == '.png':
                    mime_type = 'image/png'
                elif ext in ['.jpg', '.jpeg']:
                    mime_type = 'image/jpeg'
                else:
                    mime_type = 'image/png'  # Default to PNG
                
                image_data_url = f'data:{mime_type};base64,{base64_image}'
                print(f"[DEBUG] call_openai_sync() - Base64 encoded image (size: {len(base64_image)} chars, MIME: {mime_type})", flush=True)
                
                messages.append({
                    'role': 'user',
                    'content': [
                        {'type': 'text', 'text': prompt},
                        {
                            'type': 'image_url',
                            'image_url': {
                                'url': image_data_url
                            }
                        }
                    ]
                })
        else:
            # Text-only mode
            messages.append({'role': 'user', 'content': prompt})
        
        # Make the API call (if we didn't already with URL approach)
        if not (image_url and not use_base64):
            response = client.chat.completions.create(
                model='gpt-4o',
                messages=messages,
                max_tokens=2000
            )
            
            text = response.choices[0].message.content
            
            # Check for OpenAI content policy errors
            if text and ("unable to assist" in text.lower() or "content policy" in text.lower() or "cannot process" in text.lower()):
                error_msg = f"OpenAI content policy: {text[:200]}"
                print(f"[DEBUG] call_openai_sync() - Content policy error detected: {text[:200]}...", flush=True)
                sys.stdout.flush()
                return { 'error': error_msg, 'text': text }
            
            print(f"[DEBUG] call_openai_sync() - OpenAI response received, length: {len(text)} characters", flush=True)
            print(f"[DEBUG] call_openai_sync() - First 200 chars: {text[:200]}...", flush=True)
            sys.stdout.flush()
            return { 'text': text }
    except Exception as e:
        error_msg = str(e)
        print(f"[DEBUG] call_openai_sync() - ERROR: {error_msg}", flush=True)
        import traceback
        traceback.print_exc()
        sys.stdout.flush()
        return { 'error': error_msg, 'prompt': prompt[:200] + '...' if len(prompt) > 200 else prompt }

@app.post('/idea')
async def idea(request: Request, authorization: str = Header(None)):
    print("[DEBUG] /idea endpoint - Request received")
    if authorization != f'Bearer {LOCAL_TOKEN}':
        print("[DEBUG] /idea endpoint - Authorization failed")
        raise HTTPException(status_code=403, detail='forbidden')
    
    # Get image_path from request body
    try:
        body = await request.json()
        image_path = body.get('image_path') if body else None
    except:
        body = None
        image_path = None
    
    if image_path:
        print(f"[DEBUG] /idea endpoint - Using provided image_path: {image_path}")
    else:
        # If no image_path provided, capture screenshot
        print("[DEBUG] /idea endpoint - Step 1: Capturing screenshot...")
        image_path = do_capture()
        print(f"[DEBUG] /idea endpoint - Screenshot captured: {image_path}")
    
    print("[DEBUG] /idea endpoint - Step 2: Preparing prompt for OpenAI...")
    # Send image directly to GPT-4o vision
    prompt = IDEA_PROMPT
    system_prompt = IDEA_SYSTEM_PROMPT
    print(f"[DEBUG] /idea endpoint - Prompt prepared, length: {len(prompt)} characters")
    
    print("[DEBUG] /idea endpoint - Step 3: Calling OpenAI with image...")
    res = await call_openai_sync(prompt, system=system_prompt, image_path=image_path)
    print(f"[DEBUG] /idea endpoint - Response received: {list(res.keys())}")
    return res

@app.post('/code')
async def code(request: Request, authorization: str = Header(None)):
    print("[DEBUG] /code endpoint - Request received")
    if authorization != f'Bearer {LOCAL_TOKEN}':
        print("[DEBUG] /code endpoint - Authorization failed")
        raise HTTPException(status_code=403, detail='forbidden')
    
    # Get image_path from request body
    try:
        body = await request.json()
        image_path = body.get('image_path') if body else None
    except:
        body = None
        image_path = None
    
    if image_path:
        print(f"[DEBUG] /code endpoint - Using provided image_path: {image_path}")
    else:
        # If no image_path provided, capture screenshot
        print("[DEBUG] /code endpoint - Step 1: Capturing screenshot...")
        image_path = do_capture()
        print(f"[DEBUG] /code endpoint - Screenshot captured: {image_path}")
    
    print("[DEBUG] /code endpoint - Step 2: Preparing prompt for OpenAI...")
    # Send image directly to GPT-4o vision
    prompt = CODE_PROMPT
    system_prompt = CODE_SYSTEM_PROMPT
    print(f"[DEBUG] /code endpoint - Prompt prepared, length: {len(prompt)} characters")
    
    print("[DEBUG] /code endpoint - Step 3: Calling OpenAI with image...")
    res = await call_openai_sync(prompt, system=system_prompt, image_path=image_path)
    print("[DEBUG] /code endpoint - OpenAI response received")
    return res

@app.post('/walkthrough')
async def walkthrough(request: Request, authorization: str = Header(None)):
    print("[DEBUG] /walkthrough endpoint - Request received")
    if authorization != f'Bearer {LOCAL_TOKEN}':
        print("[DEBUG] /walkthrough endpoint - Authorization failed")
        raise HTTPException(status_code=403, detail='forbidden')
    
    # Get image_path from request body
    try:
        body = await request.json()
        image_path = body.get('image_path') if body else None
    except:
        body = None
        image_path = None
    
    if image_path:
        print(f"[DEBUG] /walkthrough endpoint - Using provided image_path: {image_path}")
    else:
        # If no image_path provided, capture screenshot
        print("[DEBUG] /walkthrough endpoint - Step 1: Capturing screenshot...")
        image_path = do_capture()
        print(f"[DEBUG] /walkthrough endpoint - Screenshot captured: {image_path}")
    
    print("[DEBUG] /walkthrough endpoint - Step 2: Preparing prompt for OpenAI...")
    # Send image directly to GPT-4o vision
    prompt = WALKTHROUGH_PROMPT
    system_prompt = WALKTHROUGH_SYSTEM_PROMPT
    print(f"[DEBUG] /walkthrough endpoint - Prompt prepared, length: {len(prompt)} characters")
    
    print("[DEBUG] /walkthrough endpoint - Step 3: Calling OpenAI with image...")
    res = await call_openai_sync(prompt, system=system_prompt, image_path=image_path)
    print("[DEBUG] /walkthrough endpoint - OpenAI response received")
    return res

@app.post('/tests')
async def tests(authorization: str = Header(None)):
    if authorization != f'Bearer {LOCAL_TOKEN}':
        raise HTTPException(status_code=403, detail='forbidden')
    prompt = TESTS_PROMPT
    system_prompt = TESTS_SYSTEM_PROMPT
    res = await call_openai_sync(prompt, system=system_prompt)
    return res

@app.post('/moveLeft')
async def move_left(authorization: str = Header(None)):
    return { 'moved': 'left' }
@app.post('/moveRight')
async def move_right(authorization: str = Header(None)):
    return { 'moved': 'right' }
@app.post('/moveUp')
async def move_up(authorization: str = Header(None)):
    return { 'moved': 'up' }
@app.post('/moveDown')
async def move_down(authorization: str = Header(None)):
    return { 'moved': 'down' }

# Print route count after all routes are defined
print(f"\n[DEBUG] All routes defined. Total routes: {len(app.routes)}", flush=True)
for route in app.routes:
    if hasattr(route, 'methods') and hasattr(route, 'path'):
        methods = ', '.join(sorted(route.methods)) if hasattr(route, 'methods') else 'N/A'
        print(f"[DEBUG] Route: {methods} {route.path}", flush=True)
print("[DEBUG] End of route listing\n", flush=True)
sys.stdout.flush()

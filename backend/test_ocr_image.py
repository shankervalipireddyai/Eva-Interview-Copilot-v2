#!/usr/bin/env python3
"""Test OCR with a specific image file"""
import sys
import os

# Add the backend directory to the path so we can import app
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import ocr_text

def test_ocr():
    image_path = r"C:\Users\shank\AppData\Local\Temp\tmpgj6y8xq9.png"
    
    print("="*60)
    print("TESTING OCR WITH SPECIFIC IMAGE")
    print("="*60)
    print(f"Image path: {image_path}")
    print(f"Image exists: {os.path.exists(image_path)}")
    
    if not os.path.exists(image_path):
        print(f"ERROR: Image file does not exist at {image_path}")
        return
    
    # Get file size
    file_size = os.path.getsize(image_path)
    print(f"Image file size: {file_size} bytes ({file_size/1024:.2f} KB)")
    print("="*60)
    print("Starting OCR...")
    print("-"*60)
    
    try:
        import time
        start_time = time.time()
        text = ocr_text(image_path)
        duration = time.time() - start_time
        
        print("-"*60)
        print("OCR COMPLETE")
        print(f"Duration: {duration:.2f} seconds ({duration*1000:.0f}ms)")
        print("="*60)
        print(f"Extracted text length: {len(text)} characters")
        print("-"*60)
        
        if text:
            print("EXTRACTED TEXT:")
            print("-"*60)
            print(text)
            print("-"*60)
        else:
            print("WARNING: No text extracted!")
        
        print("="*60)
        
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_ocr()


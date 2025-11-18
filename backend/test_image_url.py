#!/usr/bin/env python3
"""
Quick test to verify image URL generation works correctly
"""
import os
import sys
import urllib.parse

# Test URL generation
test_path = r"C:\Users\shank\AppData\Local\Temp\test.png"

# Simulate different LOCAL_HOST values
print("Testing image URL generation:\n")

# Local URL
local_host = '127.0.0.1'
local_port = 8000
encoded_path = urllib.parse.quote(test_path, safe='')
local_url = f'http://{local_host}:{local_port}/images/{encoded_path}'
print(f"1. Local URL (won't work with OpenAI):")Features:
Code highlighting in all tabs: any code block in OpenAI responses is highlighted
Consistent styling: all tabs use the same VS Code Dark+ theme
Markdown rendering: headers, lists, and formatting are rendered properly
Error handling: content policy errors are displayed clearly
Restart the Electron app and test. Code blocks in the Idea, Code, Walkthrough, and Tests tabs will be highlighted with syntax colors, and markdown will be rendered properly.
print(f"   {local_url}\n")

# Ngrok URL (example)
ngrok_host = 'abc123.ngrok.io'
ngrok_url = f'https://{ngrok_host}/images/{encoded_path}'
print(f"2. Ngrok URL (will work with OpenAI):")
print(f"   {ngrok_url}\n")

# Test URL encoding
print("3. URL encoding test:")
print(f"   Original path: {test_path}")
print(f"   Encoded path:  {encoded_path}")
print(f"   Decoded back:  {urllib.parse.unquote(encoded_path)}")
print(f"   Match: {test_path == urllib.parse.unquote(encoded_path)}\n")

print("[OK] URL generation test complete")


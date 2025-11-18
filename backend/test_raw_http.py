#!/usr/bin/env python3
"""Test raw HTTP connection to backend"""
import socket
import time

def test_raw_connection():
    print("="*60)
    print("TESTING RAW HTTP CONNECTION")
    print("="*60)
    
    try:
        # Create socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        
        print("Connecting to 127.0.0.1:8000...")
        sock.connect(('127.0.0.1', 8000))
        print("SUCCESS: TCP connection established")
        
        # Send HTTP GET request for /test endpoint
        request = "GET /test HTTP/1.1\r\nHost: 127.0.0.1:8000\r\n\r\n"
        print(f"Sending request: {request}")
        sock.sendall(request.encode())
        
        # Receive response
        response = sock.recv(4096).decode('utf-8', errors='ignore')
        print("Response received:")
        print("-"*60)
        print(response[:500])  # First 500 chars
        print("-"*60)
        
        sock.close()
        
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_raw_connection()


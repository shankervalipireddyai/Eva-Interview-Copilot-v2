"""Test script to verify app.py loads correctly and routes are registered"""
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

print("="*60)
print("TESTING APP.PY LOADING")
print("="*60)

try:
    print("\n1. Importing app module...")
    import app
    print("   ✓ Import successful")
    
    print("\n2. Checking app object...")
    if hasattr(app, 'app'):
        app_obj = app.app
        print(f"   ✓ App object found: {app_obj}")
        print(f"   ✓ App type: {type(app_obj)}")
    else:
        print("   ✗ ERROR: No 'app' object found in module")
        sys.exit(1)
    
    print("\n3. Checking routes...")
    routes = app_obj.routes
    print(f"   Total routes: {len(routes)}")
    
    if len(routes) == 0:
        print("   ✗ ERROR: No routes registered!")
        sys.exit(1)
    
    print("\n4. Listing all routes:")
    for route in routes:
        if hasattr(route, 'methods') and hasattr(route, 'path'):
            methods = ', '.join(sorted(route.methods)) if hasattr(route, 'methods') else 'N/A'
            print(f"   - {methods:20} {route.path}")
        elif hasattr(route, 'path'):
            print(f"   - {'N/A':20} {route.path}")
    
    print("\n5. Testing specific routes:")
    test_routes = ['/test', '/screenshot', '/health', '/capture']
    for test_path in test_routes:
        found = False
        for route in routes:
            if hasattr(route, 'path') and route.path == test_path:
                found = True
                methods = ', '.join(sorted(route.methods)) if hasattr(route, 'methods') else 'N/A'
                print(f"   ✓ {test_path} found ({methods})")
                break
        if not found:
            print(f"   ✗ {test_path} NOT FOUND")
    
    print("\n" + "="*60)
    print("APP LOADING TEST COMPLETE")
    print("="*60)
    
except Exception as e:
    print(f"\n✗ ERROR during import: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)


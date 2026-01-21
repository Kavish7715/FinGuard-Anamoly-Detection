import sys
import subprocess
import os

def check_install(package):
    try:
        __import__(package)
        return True
    except ImportError:
        return False

def main():
    print("Checking dependencies...")
    required = ['fastapi', 'uvicorn', 'pandas', 'numpy', 'joblib', 'hdbscan', 'sklearn']
    missing = []
    
    for package in required:
        if not check_install(package):
            missing.append(package)
    
    if missing:
        print(f"Missing dependencies: {', '.join(missing)}")
        print("Please run: pip install -r requirements.txt")
        return

    print("Starting FinGuard Dashboard...")
    import uvicorn
    # Run the app
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)

if __name__ == "__main__":
    main()

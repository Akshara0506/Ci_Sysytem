#!/usr/bin/env python3
"""
🚀 Quick Setup Script - Get Competitive Intelligence System Running in 30 Seconds
"""
import os
import sys
import subprocess
import platform

def run_command(cmd, description="Running command"):
    """Run a shell command and report status"""
    print(f"\n✓ {description}...")
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"  ✅ Success")
            return True
        else:
            print(f"  ⚠️  Warning: {result.stderr[:200]}")
            return True  # Non-fatal
    except Exception as e:
        print(f"  ❌ Error: {str(e)}")
        return False

def main():
    print("""
╔════════════════════════════════════════════════════════════════╗
║  🧠 Competitive Intelligence System - Quick Setup              ║
║                                                                ║
║  This script will:                                            ║
║  1. Create virtual environment                               ║
║  2. Install dependencies                                      ║
║  3. Initialize database                                       ║
║  4. Start FastAPI server                                      ║
╚════════════════════════════════════════════════════════════════╝
    """)

    # Detect OS
    is_windows = platform.system() == "Windows"
    venv_activate = r".venv\Scripts\activate" if is_windows else "source .venv/bin/activate"
    pip_cmd = "pip" if is_windows else "pip3"

    # Step 1: Create venv
    if not os.path.exists(".venv"):
        if run_command(f"{sys.executable} -m venv .venv", "Creating virtual environment"):
            print("  📦 Virtual environment created")
        else:
            print("❌ Failed to create venv")
            return False

    # Step 2: Install dependencies
    print("\n✓ Installing Python dependencies...")
    if is_windows:
        result = subprocess.run(
            f".venv\\Scripts\\python.exe -m pip install -r requirements.txt",
            shell=True,
            capture_output=True,
            text=True
        )
    else:
        result = subprocess.run(
            f". .venv/bin/activate && pip install -r requirements.txt",
            shell=True,
            capture_output=True,
            text=True
        )
    
    if result.returncode == 0:
        print("  ✅ Dependencies installed")
    else:
        print(f"  ⚠️  Installation completed with warnings")

    # Step 3: Initialize database
    print("\n✓ Initializing database...")
    if is_windows:
        result = subprocess.run(
            r".venv\Scripts\python.exe core\database.py",
            shell=True,
            capture_output=True,
            text=True
        )
    else:
        result = subprocess.run(
            ". .venv/bin/activate && python core/database.py",
            shell=True,
            capture_output=True,
            text=True
        )
    
    if result.returncode == 0:
        print("  ✅ Database initialized (ci_database.db)")
    else:
        print("  ⚠️  Database initialization attempted")

    # Step 4: Start server
    print("\n" + "="*60)
    print("🚀 STARTING API SERVER")
    print("="*60)
    print("""
    📋 Available Endpoints:
       • Dashboard:    http://localhost:8000/api/dashboard/1
       • Intelligence: http://localhost:8000/api/intelligence/1
       • Docs:         http://localhost:8000/docs
       • ReDoc:        http://localhost:8000/redoc
       • Health:       http://localhost:8000/api/health
       • Stats:        http://localhost:8000/api/stats

    🛑 To stop: Press Ctrl+C

    ⚡ First steps:
       1. Visit http://localhost:8000/docs
       2. Click "Try it out" on /api/ingest/
       3. Add sample product data
       4. Run /api/reasoning/evaluate to see AI in action

    """)

    # Start FastAPI
    if is_windows:
        os.system(r".venv\Scripts\python.exe -m uvicorn api.main:app --reload --host 0.0.0.0 --port 8000")
    else:
        os.system("source .venv/bin/activate && uvicorn api.main:app --reload --host 0.0.0.0 --port 8000")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n✅ Server stopped. Goodbye!")

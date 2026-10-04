import os
import subprocess
import shutil
import sys
from pathlib import Path

def main():
    root_dir = Path(__file__).resolve().parent
    dist_dir = root_dir / "frontend" / "src-tauri" / "bin"
    build_dir = root_dir / "build_backend"

    # Clean previous build
    if dist_dir.exists():
        shutil.rmtree(dist_dir)
    if build_dir.exists():
        shutil.rmtree(build_dir)
        
    os.makedirs(dist_dir, exist_ok=True)
    
    frontend_dir = root_dir / "frontend"
    frontend_dist = frontend_dir / "dist"
    
    if not frontend_dist.exists():
        print("frontend/dist not found. Running npm run build...")
        build_result = subprocess.run(["npm", "run", "build"], cwd=frontend_dir, shell=True)
        if build_result.returncode != 0:
            print("Frontend build failed.")
            sys.exit(1)
            
    if not frontend_dist.exists():
        print("FATAL: frontend/dist still does not exist after build.")
        sys.exit(1)
    
    # Install local playwright browsers
    browsers_dir = root_dir / "playwright_browsers"
    print(f"Installing Playwright Chromium to {browsers_dir}...")
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(browsers_dir)
    install_cmd = [sys.executable, "-m", "playwright", "install", "chromium"]
    install_result = subprocess.run(install_cmd)
    
    if install_result.returncode != 0:
        print("Playwright Chromium installation failed.")
        sys.exit(1)
        
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name", "backend",
        "--onefile",
        "--noconfirm",
        "--distpath", str(dist_dir),
        "--workpath", str(build_dir),
        "--specpath", str(build_dir),
        
        # Add required data folders using absolute paths
        "--add-data", f"{root_dir / 'app' / 'database' / 'alembic'}{os.pathsep}app/database/alembic",
        "--add-data", f"{root_dir / 'app' / 'database' / 'alembic.ini'}{os.pathsep}app/database",
        "--add-data", f"{root_dir / 'assets'}{os.pathsep}assets",
        "--add-data", f"{root_dir / 'resources'}{os.pathsep}resources",
        "--add-data", f"{browsers_dir}{os.pathsep}playwright_browsers",
        "--add-data", f"{frontend_dist}{os.pathsep}frontend/dist",
        
        # Include core web server stuff
        "--hidden-import", "uvicorn.logging",
        "--hidden-import", "uvicorn.loops",
        "--hidden-import", "uvicorn.loops.auto",
        "--hidden-import", "uvicorn.protocols",
        "--hidden-import", "uvicorn.protocols.http",
        "--hidden-import", "uvicorn.protocols.http.auto",
        "--hidden-import", "uvicorn.protocols.websockets",
        "--hidden-import", "uvicorn.protocols.websockets.auto",
        "--hidden-import", "uvicorn.lifespan",
        "--hidden-import", "uvicorn.lifespan.on",
        "--hidden-import", "uvicorn.lifespan.off",
        
        # Database / Pydantic
        "--hidden-import", "sqlalchemy.ext.asyncio",
        "--hidden-import", "sqlalchemy.sql.default_comparator",
        "--hidden-import", "sqlite3",
        "--hidden-import", "aiosqlite",
        "--hidden-import", "bcrypt",
        
        # Collect everything from our app to be safe
        "--collect-all", "app",
        "--collect-all", "reportlab",
        "--collect-all", "openpyxl",
        
        "main.py"
    ]
    
    print(f"Running PyInstaller: {' '.join(cmd)}")
    result = subprocess.run(cmd)
    
    if result.returncode != 0:
        print("Backend packaging failed.")
        sys.exit(1)
        
    print("Backend packaged successfully.")
    print(f"Executable created at: {dist_dir / 'backend.exe'}")

if __name__ == "__main__":
    main()

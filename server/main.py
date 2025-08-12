import os
import shutil
import json
import uuid
from pathlib import Path
from fastapi import FastAPI, UploadFile, Form, HTTPException, Depends, status
from fastapi.security import APIKeyQuery
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

# Initialize FastAPI application
app = FastAPI()

# Define paths for configuration and storage
BASE_DIR = Path(__file__).parent  # Project root directory
CONFIG_FILE = BASE_DIR / "file_config.json"  # Configuration file path
FILES_DIR = BASE_DIR / "files"  # Directory for downloadable files
UPLOADS_DIR = BASE_DIR / "uploads"  # Temporary directory for uploads

# Create necessary directories if they don't exist
FILES_DIR.mkdir(exist_ok=True)
UPLOADS_DIR.mkdir(exist_ok=True)

# Initialize configuration file if it doesn't exist
if not CONFIG_FILE.exists():
    with open(CONFIG_FILE, "w") as f:
        json.dump({}, f)  # Create empty JSON config

# Set up Jinja2 templates
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# API key authentication setup for protected downloads
token_auth = APIKeyQuery(name="token", auto_error=False)

def load_config():
    """Load configuration from JSON file"""
    with open(CONFIG_FILE) as f:
        return json.load(f)

def save_config(config):
    """Save configuration to JSON file"""
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)

@app.get("/", response_class=HTMLResponse)
async def index():
    """Main page displaying visible files"""
    config = load_config()
    visible_files = []

    # Iterate through files in storage directory
    for filename in os.listdir(FILES_DIR):
        file_info = config.get(filename, {})
        # Only include files marked as visible
        if file_info.get("visible", True):
            visible_files.append({
                "name": filename,
                "protected": file_info.get("protected", False)
            })

    # Render index template with visible files
    return templates.get_template("index.html").render(files=visible_files)

@app.get("/download/{filename}")
async def download_file(filename: str, token: str = Depends(token_auth)):
    """Endpoint for file downloads with optional token protection"""
    file_path = FILES_DIR / filename

    # Check if file exists
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    config = load_config()
    file_config = config.get(filename, {})

    # Check file visibility
    if not file_config.get("visible", True):
        raise HTTPException(status_code=404, detail="File not found")

    # Check token protection
    if file_config.get("protected", False):
        if not token or token != file_config.get("token", ""):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Token required for download"
            )

    # Return file if all checks pass
    return FileResponse(file_path, filename=filename)

@app.get("/upload", response_class=HTMLResponse)
async def upload_form():
    """Display file upload form"""
    return templates.get_template("upload.html").render()

@app.post("/upload")
async def upload_file(
        file: UploadFile,  # Uploaded file object
        visible: bool = Form(True),  # Visibility setting from form
        protected: bool = Form(False),  # Protection setting from form
        token: str = Form("")  # Download token (if protected)
):
    """Process file upload with configuration settings"""
    # Save uploaded file to temporary location
    upload_path = UPLOADS_DIR / file.filename
    with open(upload_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Generate unique filename to prevent conflicts
    unique_name = f"{uuid.uuid4().hex}_{file.filename}"
    final_path = FILES_DIR / unique_name
    shutil.move(upload_path, final_path)

    # Update configuration
    config = load_config()

    config[unique_name] = {
        "original_name": file.filename,
        "visible": visible,
        "protected": protected,
        "token": token if protected else ""  # Only store token if protected
    }

    save_config(config)
    return RedirectResponse(url="/", status_code=303)

# Serve static files (CSS, JS, images)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

if __name__ == "__main__":
    import uvicorn
    # Start Uvicorn server
    uvicorn.run(app, host="0.0.0.0", port=8000)
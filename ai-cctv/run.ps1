# Run AI CCTV Analytics (from ai-cctv folder with venv activated)
# If venv is not activated: .\.venv\Scripts\Activate.ps1
# Install deps first: pip install -r requirements.txt
Set-Location $PSScriptRoot
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

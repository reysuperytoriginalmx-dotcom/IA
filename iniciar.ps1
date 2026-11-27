Set-Location "C:\JarvisIA"
& "C:\JarvisIA\venv\Scripts\Activate.ps1"
cd backend
python -m uvicorn main:app --reload --port 8000


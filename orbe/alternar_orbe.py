import urllib.request, subprocess, os, psutil
PYTHONW = r"C:\Users\reysu\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.12_qbz5n2kfra8p0\pythonw.exe"
NO_WINDOW = 0x08000000
try:
    urllib.request.urlopen("http://127.0.0.1:5151/alternar", timeout=2).read()
except Exception:
    subprocess.Popen([PYTHONW, "C:/JarvisIA/orbe/lanzar_orbe.py"], cwd="C:/JarvisIA/orbe", creationflags=NO_WINDOW)

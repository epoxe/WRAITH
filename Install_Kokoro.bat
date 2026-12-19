@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run Install.bat first.
 pause
 exit /b 1
)
.venv\Scripts\python.exe -m pip install "kokoro-onnx>=0.4,<1" || goto fail
.venv\Scripts\python.exe setup_kokoro.py || goto fail
echo Kokoro installed. Select it under Settings - Audio.
pause
exit /b 0
:fail
echo Kokoro installation failed. Piper or Windows fallback remains available.
pause
exit /b 1

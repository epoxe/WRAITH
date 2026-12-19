@echo off
cd /d "%~dp0"
py -3.11 -m venv .venv || goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
.venv\Scripts\python.exe setup_model.py || goto fail
.venv\Scripts\python.exe -m pip install piper-tts==1.3.0
if errorlevel 1 goto voicefail
.venv\Scripts\python.exe setup_voice.py
if errorlevel 1 goto voicefail
goto kokoro
:voicefail
echo Neural voice setup failed. Windows voice fallback remains available. Run Install.bat again to retry.
:kokoro
.venv\Scripts\python.exe -m pip install "kokoro-onnx>=0.4,<1" || goto kokorofail
.venv\Scripts\python.exe setup_kokoro.py || goto kokorofail
goto ready
:kokorofail
echo Kokoro setup failed. Piper or Windows fallback remains available. Run Install_Kokoro.bat to retry.
:ready
echo Installation complete. Run Launch.bat.
pause
exit /b 0
:fail
echo Installation failed. Read the error above. Install Python 3.11 x64 first.
pause
exit /b 1

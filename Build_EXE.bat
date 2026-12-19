@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run Install.bat first.
 goto fail
)
.venv\Scripts\python.exe -m PyInstaller --version || goto fail
if exist "build\WRAITH" rmdir /s /q "build\WRAITH"
if exist "dist\WRAITH" rmdir /s /q "dist\WRAITH"
if exist "dist\WRAITH.exe" del /f /q "dist\WRAITH.exe"
if exist "dist\WRAITH.exe" goto fail
.venv\Scripts\python.exe -m PyInstaller --noconfirm --onefile --clean --windowed --noupx --name WRAITH --add-data "reaper.webp;." --add-data "sc_official_5_0.desc;." --exclude-module qwen_tts --exclude-module torch --exclude-module transformers --collect-all kokoro_onnx --collect-all phonemizer --collect-all espeakng_loader --collect-all piper --collect-all onnxruntime --collect-all vosk --collect-all pyttsx3 --collect-all sounddevice --collect-all pydirectinput --collect-all grpc --hidden-import win32cred --hidden-import pythoncom --hidden-import pywintypes --hidden-import pyttsx3.drivers --hidden-import pyttsx3.drivers.sapi5 --hidden-import PIL.WebPImagePlugin --hidden-import PIL.ImageGrab app.py || goto fail
if not exist "dist\WRAITH.exe" goto fail
.venv\Scripts\python.exe -c "from PyInstaller.archive.readers import CArchiveReader; a=CArchiveReader(r'dist\WRAITH.exe'); names={n.replace(chr(92),'/').lower().split('/')[-1] for n in a.toc}; assert 'python311.dll' in names, 'Missing Python runtime'; assert {'reaper.webp','sc_official_5_0.desc'} <= names, 'Missing application assets'; print('Embedded runtime and assets verified.')" || goto fail
echo Build complete: "%CD%\dist\WRAITH.exe"
echo Speech models remain in LOCALAPPDATA; run Install.bat on the build PC first.
pause
exit /b 0
:fail
echo Build failed. Review the errors above. No successful build is being reported.
pause
exit /b 1

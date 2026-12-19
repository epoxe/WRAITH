@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run Install.bat first.
 pause
 exit /b 1
)
echo Optional experimental Qwen setup. Requires several GB of disk and substantial RAM/VRAM.
echo For GPU use, configure a compatible CUDA PyTorch build separately before running this.
pause
.venv\Scripts\python.exe -m pip install "qwen-tts" || goto fail
.venv\Scripts\python.exe -c "from huggingface_hub import snapshot_download; from pathlib import Path; import os; snapshot_download('Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice',local_dir=str(Path(os.environ['LOCALAPPDATA'])/'EPOXE AI'/'voices'/'qwen'))" || goto fail
echo Qwen installed. Use Launch.bat, not the frozen EXE, and select Qwen under Settings - Audio.
pause
exit /b 0
:fail
echo Qwen setup failed. Kokoro or Piper remains available.
pause
exit /b 1

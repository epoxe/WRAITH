"""Download the official kokoro-onnx release assets, atomically."""
import os
from pathlib import Path
from urllib.request import urlretrieve
home=Path(os.environ['LOCALAPPDATA'])/'EPOXE AI'/'voices'/'kokoro'
home.mkdir(parents=True,exist_ok=True)
base='https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/'
for filename in ('kokoro-v1.0.onnx','voices-v1.0.bin'):
    target=home/filename
    if target.is_file() and target.stat().st_size>0:continue
    partial=target.with_suffix(target.suffix+'.part')
    print('Downloading '+filename,flush=True)
    urlretrieve(base+filename,partial)
    partial.replace(target)
print('Kokoro voice files installed.')

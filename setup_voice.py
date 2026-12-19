import os, urllib.request
from pathlib import Path
from neural_voice import MODEL_NAME
home=Path(os.environ['LOCALAPPDATA'])/'EPOXE AI'/'voices'; home.mkdir(parents=True,exist_ok=True)
base='https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_GB/alan/medium/'
for name in (MODEL_NAME+'.onnx',MODEL_NAME+'.onnx.json','MODEL_CARD'):
    target=home/name
    if target.exists() and target.stat().st_size: continue
    tmp=target.with_suffix(target.suffix+'.part')
    print('Downloading',name,flush=True)
    urllib.request.urlretrieve(base+name,tmp);tmp.replace(target)
print('Neural voice ready for personal use.')

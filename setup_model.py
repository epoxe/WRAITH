import os, urllib.request, zipfile, tempfile
from pathlib import Path
home=Path(os.environ['LOCALAPPDATA'])/'EPOXE AI';home.mkdir(parents=True,exist_ok=True)
name='vosk-model-small-en-us-0.15'
if not (home/name/'am').is_dir():
    with tempfile.TemporaryDirectory() as d:
        z=Path(d)/'model.zip'; print('Downloading local English speech model (~40 MB)...');urllib.request.urlretrieve('https://alphacephei.com/vosk/models/'+name+'.zip',z)
        with zipfile.ZipFile(z) as f:
            for member in f.infolist():
                target=(home/member.filename).resolve()
                if not target.is_relative_to(home.resolve()):raise ValueError('Unsafe archive path')
            f.extractall(home)
print('Speech model ready.')

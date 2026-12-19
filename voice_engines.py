"""Local engine selection. Optional models are loaded only when requested."""
import time
from pathlib import Path
from neural_voice import NeuralVoice
from voice_fx import VoiceFX

ENGINES={'kokoro':'Kokoro (recommended)','neural':'Piper','qwen':'Qwen3-TTS (advanced)','windows':'Windows SAPI'}
KOKORO_VOICES={'am_onyx':'Onyx (US)','am_fenrir':'Fenrir (US)','am_adam':'Adam (US)','bm_george':'George (UK)','bm_daniel':'Daniel (UK)','bm_lewis':'Lewis (UK)'}

def float_pcm(samples,rate):
    import numpy as np
    audio=np.asarray(samples,dtype=np.float32).squeeze()
    if audio.ndim!=1 or not audio.size or int(rate)<=0 or not np.isfinite(audio).all():
        raise ValueError('Invalid synthesized audio')
    return np.rint(np.clip(audio,-1,1)*32767).astype('<i2').tobytes(),int(rate)

class KokoroVoice(NeuralVoice):
    def __init__(self,home,config):
        from kokoro_onnx import Kokoro
        self.config=config; self.fx=VoiceFX()
        folder=home/'voices'/'kokoro'
        import onnxruntime as ort
        from tts_performance import PROFILES
        n=PROFILES.get(config.get('tts_profile','Gaming'),2)
        opts=ort.SessionOptions()
        if n:opts.intra_op_num_threads=n;opts.inter_op_num_threads=1;opts.add_session_config_entry('session.intra_op.allow_spinning','0')
        providers=['CPUExecutionProvider']
        if config.get('tts_device')=='GPU' and 'CUDAExecutionProvider' in ort.get_available_providers():providers.insert(0,'CUDAExecutionProvider')
        session=ort.InferenceSession(str(folder/'kokoro-v1.0.onnx'),sess_options=opts,providers=providers)
        self.model=Kokoro.from_session(session,str(folder/'voices-v1.0.bin'))
    def synthesize(self,text,length,**mood):
        name=self.config.get('kokoro_voice','bm_george')
        if name not in KOKORO_VOICES:name='bm_george'
        samples,rate=self.model.create(text,voice=name,speed=max(.5,min(2.,1/length)),lang='en-gb' if name.startswith('bm_') else 'en-us')
        return float_pcm(samples,rate)

class QwenVoice(NeuralVoice):
    def __init__(self,home,config):
        import sys
        if getattr(sys,'frozen',False):raise RuntimeError('Qwen requires source launch via Launch.bat')
        import torch
        from qwen_tts import Qwen3TTSModel
        self.config=config;self.fx=VoiceFX()
        folder=home/'voices'/'qwen'
        if not (folder/'config.json').is_file():
            raise RuntimeError('Run Install_Qwen.bat first')
        from tts_performance import PROFILES
        n=PROFILES.get(config.get('tts_profile','Gaming'),2)
        if n:torch.set_num_threads(n)
        device='cuda:0' if config.get('tts_device')=='GPU' and torch.cuda.is_available() else 'cpu'
        self.model=Qwen3TTSModel.from_pretrained(str(folder),device_map=device,dtype=torch.bfloat16 if device!='cpu' else torch.float32,attn_implementation='sdpa')
    def synthesize(self,text,length,excited=False,combat=False,critical=False):
        mood='urgent, clipped, clear, no joking' if critical else 'focused, alert, intense' if combat else 'animated and excited' if excited else 'dry, weary, understated sarcasm'
        pace='quick but articulate' if length<.85 else 'measured' if length>1.05 else 'natural'
        wavs,rate=self.model.generate_custom_voice(text=text,language='English',speaker='Ryan',instruct='Deep masculine ship computer; '+mood+'; '+pace+' pacing.')
        return float_pcm(wavs[0],rate)

class VoiceRouter:
    """One lazy model per playback lane; preserve selection and retry after cooldown."""
    def __init__(self,home,config,log=lambda msg:None,service=None):
        self.home=home;self.config=config;self.log=log;self.key=None
        self.model=None;self.actual=None;self.retry_at=0;self.service=service
    def speak(self,text,*args,**kwargs):
        key=self.config.get('voice_engine','neural')
        if key not in ENGINES:key='kokoro'
        if key=='windows':raise RuntimeError('Windows voice selected')
        if key!=self.key or (self.actual!=key and time.monotonic()>=self.retry_at):
            self.key=key;self.model=None;self.actual=None;self.retry_at=0
        choices=[key]+(['neural'] if key!='neural' else [])
        if self.actual in choices and self.model is not None:
            choices=choices[choices.index(self.actual):]
        last=None
        for name in choices:
            stop=kwargs.get('stop')
            if stop is not None and stop.is_set():return
            played=False
            callback=kwargs.get('on_pcm')
            def pcm(data):
                nonlocal played
                if data:played=True
                if callback:callback(data)
            try:
                if self.actual!=name or self.model is None:
                    from neural_voice import NeuralVoice
                    factory={'kokoro':KokoroVoice,'neural':NeuralVoice,'qwen':QwenVoice}[name]
                    self.model=RemoteVoice(self.service,name,self.config) if self.service else factory(self.home,self.config);self.actual=name
                    if name!='neural' or key!='neural':self.log('Voice active: '+ENGINES[name])
                self.model.config=self.config
                self.model.speak(text,*args,**dict(kwargs,on_pcm=pcm))
                return
            except Exception as exc:
                last=exc;self.model=None;self.actual=None;self.retry_at=time.monotonic()+60
                self.log(ENGINES[name]+' unavailable: '+str(exc))
                if played:raise RuntimeError('Voice interrupted after playback began') from exc
        raise RuntimeError('Local voice unavailable; Windows fallback required') from last

class RemoteVoice(NeuralVoice):
    def __init__(self,service,key,config):
        self.service=service;self.key=key;self.config=config;self.fx=VoiceFX();self.stop=None
    def synthesize(self,text,length,**mood):
        return self.service.synthesize(self.key,self.config,text,length,stop=self.stop,**mood)
    def speak(self,text,*args,**kwargs):
        from tts_performance import chunks
        self.stop=kwargs.get('stop')
        for part in chunks(text):
            if self.stop and self.stop.is_set():break
            super().speak(part,*args,**kwargs)

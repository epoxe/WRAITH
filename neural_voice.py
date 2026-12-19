"""Shared offline PCM playback and Piper synthesis."""
import io, wave, math, struct
from voice_fx import VoiceFX, pitch_ratio, TransmissionFX, transmission_cue
MODEL_NAME='en_GB-alan-medium'

def speed_scale(value):
    return max(.7,min(1.5,float(value)))

def volume_scale(value):
    try:
        value=float(value)
        return max(0.0,min(1.0,value)) if math.isfinite(value) else 1.0
    except (TypeError,ValueError):
        return 1.0

def apply_volume(pcm, volume):
    """Scale little-endian signed 16-bit samples without changing other audio."""
    gain=volume_scale(volume)
    if len(pcm)%2: raise ValueError('Invalid 16-bit PCM data')
    if gain==1.0: return pcm
    if gain==0.0: return bytes(len(pcm))
    try:
        import numpy as np
        return np.rint(np.frombuffer(pcm,dtype='<i2').astype(np.float32)*gain).astype('<i2').tobytes()
    except ImportError:pass
    samples=struct.unpack('<%dh'%(len(pcm)//2),pcm)
    return struct.pack('<%dh'%len(samples),*(round(x*gain) for x in samples))

class NeuralVoice:
    def __init__(self, home, config):
        from piper import PiperVoice, SynthesisConfig
        self.voice=PiperVoice.load(str(home/'voices'/(MODEL_NAME+'.onnx')),use_cuda=config.get('tts_device')=='GPU')
        self.config=config
        self.synthesis_config=SynthesisConfig
        self.fx=VoiceFX()
    def synthesize(self,text,length,**mood):
        options=self.synthesis_config(length_scale=length)
        with io.BytesIO() as buffer:
            with wave.open(buffer,'wb') as output:
                self.voice.synthesize_wav(text,output,syn_config=options)
            buffer.seek(0)
            with wave.open(buffer,'rb') as audio:
                if audio.getsampwidth()!=2 or audio.getnchannels()!=1: raise ValueError('Expected mono 16-bit PCM')
                return audio.readframes(audio.getnframes()),audio.getframerate()
    def speak(self, text, get_volume=lambda:1.0, on_pcm=None, on_glitch=None, stop=None, excited=False, combat=False, critical=False):
        import sounddevice as sd
        depth=self.config.get('voice_depth','Deep')
        glitches=bool(self.config.get('voice_glitches',True))
        self.fx.corruption=self.config.get("sim_corruption",0) if self.config.get("simulate_corruption",True) else 0
        length=speed_scale(self.config.get('neural_length_scale',0.90))*pitch_ratio(depth)*(.90 if excited else 1.0)
        try:
            if stop is not None and stop.is_set():return
            pcm,rate=self.synthesize(text,length,excited=excited,combat=combat,critical=critical)
            if stop is not None and stop.is_set():return
            profile=self.config.get('robot_voice','Tactical')
            robot=TransmissionFX(rate,profile,self.config.get('voice_layer',True),combat and self.config.get('voice_combat',True),self.config.get('voice_stutter',True))
            bass=max(0.,min(.5,float(self.config.get('voice_bass',0))))
            low=0.; alpha=1-math.exp(-2*math.pi*150/rate)
            def resonance(data):
                nonlocal low
                if not bass:return data
                samples=struct.unpack('<%dh'%(len(data)//2),data)
                out=[]
                for v in samples:
                    low+=alpha*(v-low)
                    out.append(round(max(-32768,min(32767,(v+bass*low)/(1+bass*.3)))))
                return struct.pack('<%dh'%len(out),*out)
            radio=profile!='Original' and self.config.get('voice_radio',True)
            with sd.RawOutputStream(samplerate=rate,channels=1,dtype='int16') as stream:
                def cue(kind):
                    data=transmission_cue(rate,kind)
                    block=max(2,round(rate*.02)*2)
                    for pos in range(0,len(data),block):
                        if stop is not None and stop.is_set():return
                        stream.write(apply_volume(data[pos:pos+block],get_volume()))
                if critical and self.config.get('voice_alert_cue',True):cue('alert')
                if radio:cue('open')
                for chunk,fault in self.fx.blocks(pcm,rate,depth,glitches):
                    if stop is not None and stop.is_set():
                        stream.abort();break
                    scaled=apply_volume(robot.process(resonance(chunk),fault),get_volume())
                    if on_pcm is not None: on_pcm(scaled)
                    if on_glitch is not None: on_glitch(fault)
                    stream.write(scaled)
                if radio and not (stop is not None and stop.is_set()):cue('close')
        finally:
            if on_pcm is not None: on_pcm(b'')
            if on_glitch is not None: on_glitch(False)

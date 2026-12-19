"""Persistent isolated synthesis worker; playback remains in the UI process."""
import os, sys, threading, multiprocessing as mp, time, re
from collections import OrderedDict
from pathlib import Path
PROFILES={'Gaming':2,'Balanced':4,'Maximum quality':0}

def configure_worker(profile):
    n=PROFILES.get(profile,2)
    if n:
        for key in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
            os.environ[key]=str(n)
        if sys.platform=='win32':
            import ctypes
            k=ctypes.windll.kernel32
            k.GetCurrentProcess.restype=ctypes.c_void_p
            k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()),0x4000 if profile=='Gaming' else 0x20)
        else:
            try:os.nice(5 if profile=='Gaming' else 0)
            except OSError:pass

def chunks(text):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+',text) if s.strip()]

def worker(conn,home,profile):
    configure_worker(profile)
    from voice_engines import KokoroVoice,QwenVoice
    from neural_voice import NeuralVoice
    factories={'kokoro':KokoroVoice,'neural':NeuralVoice,'qwen':QwenVoice}
    model=None; active=None; cache=OrderedDict()
    while True:
        try: key,cfg,text,length,mood=conn.recv()
        except (EOFError,OSError):break
        try:
            identity=(key,cfg.get('tts_device','CPU'))
            if identity!=active:
                model=None;active=None;cache.clear()
                model=factories[key](Path(home),cfg);active=identity
            model.config=cfg
            ck=(identity,cfg.get('kokoro_voice'),text,length,tuple(sorted(mood.items())))
            if ck in cache:
                result=cache[ck];cache.move_to_end(ck)
            else:
                result=model.synthesize(text,length,**mood)
                if mood.get('critical') or len(text)<=100:
                    cache[ck]=result
                    while len(cache)>32:cache.popitem(last=False)
            conn.send((True,result))
        except Exception as e:conn.send((False,str(e)))

class SynthesisService:
    def __init__(self,home):
        self.home=home;self.lock=threading.Lock();self.proc=None;self.conn=None;self.profile=None;self.closed=False
    def _reset(self):
        if self.conn:self.conn.close()
        if self.proc:
            if self.proc.is_alive():self.proc.terminate()
            self.proc.join(1)
        self.proc=self.conn=None
    def close(self):
        self.closed=True
        with self.lock:self._reset()
    def synthesize(self,key,cfg,text,length,stop=None,**mood):
        while not self.lock.acquire(timeout=.05):
            if self.closed or (stop and stop.is_set()):return b'',24000
        try:
            if self.closed or (stop and stop.is_set()):return b'',24000
            profile=cfg.get('tts_profile','Gaming')
            if not self.proc or not self.proc.is_alive() or profile!=self.profile:
                self._reset();ctx=mp.get_context('spawn');self.conn,child=ctx.Pipe();self.proc=ctx.Process(target=worker,args=(child,str(self.home),profile),daemon=True);self.proc.start();child.close();self.profile=profile
            self.conn.send((key,dict(cfg),text,length,mood))
            deadline=time.monotonic()+180
            cancelled=False
            while not self.conn.poll(.05):
                if self.closed or not self.proc.is_alive() or time.monotonic()>deadline:
                    self._reset();raise RuntimeError('TTS worker stopped or timed out')
                cancelled=cancelled or bool(stop and stop.is_set())
            ok,result=self.conn.recv()
            if cancelled or (stop and stop.is_set()):return b'',24000
            if not ok:raise RuntimeError(result)
            return result
        finally:self.lock.release()

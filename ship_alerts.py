"""Read-only warning logic. Unknown readings are never damage."""
import math,time

DAMAGE_ALERT_COOLDOWN=20.0

def ratio(v):
    return v if type(v) in (int,float) and math.isfinite(v) and 0<=v<=1 else None

def readings(frame):
    ship=frame.get('vehicle',{}).get('state',{})
    hp=frame.get('actor',{}).get('vitals',{}).get('health',{})
    a,b=hp.get('current'),hp.get('max')
    pilot=ratio(a/b) if type(a) in (float,int) and type(b) in (float,int) and b>0 else None
    return ship,{'Hull':ratio(ship.get('health')),'Shields':ratio(ship.get('shields',{}).get('level')),'Pilot':pilot}

def shield_faces(frame):
    raw=frame.get('vehicle',{}).get('state',{}).get('shields',{}).get('faces',[])
    return {('Shield face '+('front','back','left','right')[i] if len(raw) in (2,4) else 'Shield face bubble'):ratio(v) for i,v in enumerate(raw[:16]) if ratio(v) is not None} if isinstance(raw,list) else {}

def display(frame,spoken=False):
    ship,values=readings(frame)
    values.update(shield_faces(frame))
    parts=[f'{key} {round(value*100)}'+(' percent' if spoken else '%') for key,value in values.items() if value is not None]
    if not parts:return 'Connected. Waiting for readings.'
    return ('. ' if spoken else ' | ').join(parts)+('.' if spoken else '')

class Watch:
    def __init__(self):
        self.previous={};self.cool={};self.ship=None;self.mode=None
    def update(self,frame,now=None):
        now=time.monotonic() if now is None else now
        ship,values=readings(frame)
        values.update(shield_faces(frame))
        identity=ship.get('name') or ship.get('class_name')
        mode=ship.get('master_mode',{}).get('mode')
        if identity!=self.ship:
            self.previous.clear();self.cool.clear()
        if mode!=self.mode or 'NAV' in str(mode) or ship.get('power',{}).get('shield_generators') is False:
            self.previous.pop('Shields',None)
            for k in list(self.previous):
                if k.startswith('Shield face '):self.previous.pop(k,None)
        for k in list(self.previous):
            if k.startswith('Shield face ') and k not in values:self.previous.pop(k,None)
        self.ship=identity;self.mode=mode
        alerts=[]
        for key,value in values.items():
            if value is None:
                self.previous.pop(key,None)
                continue
            old,at=self.previous.get(key,(value,now))
            self.previous[key]=(value,now)
            if now-at>=3 or value>=old:continue
            face=key.startswith('Shield face ')
            limit=.25 if face else {'Hull':.30,'Shields':.25,'Pilot':.30}[key]
            severity=2 if value==0 else 1 if value<=limit else 0
            crossed=(old>limit>=value or old>0==value)
            if not crossed and old-value<.0001:continue
            last=self.cool.get(key,(-100,-1))
            if now-last[0]<DAMAGE_ALERT_COOLDOWN and (severity<=last[1] or not crossed):continue
            self.cool[key]=(now,severity)
            remaining=f'{round(100*value)} percent.'
            if face:
                if not crossed:continue
                line=key+' depleted.' if value==0 else key+' critical. '+remaining
                key='Shields'
            elif key=='Shields':
                line='Shields down.' if value==0 else ('Shields critical. ' if severity else 'Shields falling. ')+remaining
            elif key=='Hull':
                line=('Hull critical. ' if severity else 'Taking hull damage. ')+remaining
            else:
                line=('Pilot health critical. ' if severity else 'Pilot injured. ')+remaining
            alerts.append((key,line))
        return alerts

def priority(line):
    text=line.lower()
    if any(x in text for x in ('hull critical','pilot health critical','missile warning','oxygen critical','proximity warning')):return 0
    if 'critical' in text or 'shields down' in text or ('shield face' in text and 'depleted' in text):return 1
    return 2

def enqueue(app,line):
    rank=priority(line)
    if app.alert_active.is_set() and rank<app.alert_rank:
        app.alert_stop.set()
    app.alarms.put((rank,time.monotonic(),line))

def play_warning(app,voice,line,rank):
    # Dedicated voice lane keeps ordinary synthesis off the warning path.
    voice.config=dict(app.cfg,voice_glitches=False,simulate_corruption=False)
    if voice.config.get('robot_voice','Tactical')=='Heavy Cyborg':voice.config['robot_voice']='Synthetic'
    if rank<2:
        voice.config['neural_length_scale']=float(app.cfg.get('neural_length_scale',.90))*(.92 if rank==0 else .96)
    voice.speak(line,lambda:app.volume,on_pcm=app.alert_audio,stop=app.alert_stop,combat=getattr(app,'combat_active',False),critical=rank==0)

def speak_alerts(app,home):
    import queue
    from voice_engines import VoiceRouter
    voice=VoiceRouter(home,dict(app.cfg),lambda msg:app.events.put(('log',msg)),service=getattr(app,'tts_service',None))
    windows=None
    while not app.stop.is_set():
        try:rank,when,line=app.alarms.get(timeout=.2)
        except queue.Empty:continue
        if time.monotonic()-when>3 or app.volume<=0:continue
        app.alert_stop.clear()
        app.alert_rank=rank
        app.alert_active.set()
        app.interrupt.set()
        try:
            if app.cfg.get('voice_engine','neural')!='windows':
                try:
                    play_warning(app,voice,line,rank)
                    continue
                except Exception as exc:
                    app.events.put(('log','Alert playback error. '+str(exc)))
                    if 'after playback began' in str(exc):continue
            if app.alert_stop.is_set():continue
            if windows is None:
                import pythoncom,win32com.client
                pythoncom.CoInitialize()
                windows=win32com.client.Dispatch('SAPI.SpVoice')
                voices=windows.GetVoices()
                idx=int(app.cfg.get('voice_index',0))
                if 0<=idx<voices.Count:windows.Voice=voices.Item(idx)
            app.alert_fallback=True
            windows.Volume=round(app.volume*100)
            windows.Rate=2-rank
            windows.Speak(line,17)
            while not windows.WaitUntilDone(25):
                if app.alert_stop.is_set() or app.stop.is_set():
                    windows.Speak('',3);break
        except Exception as exc:
            app.events.put(('log','Warning audio unavailable. '+str(exc)))
        finally:
            app.alert_fallback=False
            app.alert_pcm=(0.,0.)
            app.alert_active.clear()

def dashboard(frame):
    """Use exact integers for protobuf int64 wallet values, including zero."""
    _,values=readings(frame)
    balance=frame.get('actor',{}).get('state',{}).get('uec_balance')
    if isinstance(balance,str) and balance.lstrip('-').isdigit() and len(balance)<=20:
        try:balance=int(balance)
        except ValueError:balance=None
    wallet=f'{balance:,}' if type(balance) is int and -(2**63)<=balance<2**63 else '—'
    percentages=tuple('—' if values[k] is None else f'{round(values[k]*100)}%'
                      for k in ('Shields','Hull','Pilot'))
    return percentages+(wallet,)

class Needs:
    """One reminder per low gauge until a valid recovery reading."""
    def __init__(self):
        self.warned=set()

    def update(self,frame,config,ready):
        vitals=frame.get('actor',{}).get('vitals',{})
        low=[]
        for key in ('Hunger','Thirst'):
            gauge=vitals.get(key.lower())
            if not isinstance(gauge,dict):continue
            value,limit=gauge.get('current'),gauge.get('max')
            if not all(type(n) in (float,int) and math.isfinite(n) for n in (value,limit)):continue
            if limit<=0 or not 0<=value<=limit:continue
            if value/limit>=.75:
                self.warned.discard(key)
            elif key not in self.warned and config.get('warn_'+key,True):
                low.append(key)
        if not ready or not low:return
        self.warned.update(low)
        if len(low)==2:return 'Captain, time for a bite to eat and some water. Both are below seventy-five percent.'
        if low[0]=='Hunger':return 'Captain, your nutrition is below seventy-five percent. Grab something to eat.'
        return 'Captain, your hydration is below seventy-five percent. Time for some water.'

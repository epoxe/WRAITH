"""Read-only tactical alerts; absent fields never imply a threat."""
import time, re, math
from ship_alerts import ratio

def warning_level(value):
    if type(value) is int: return 2 if value in (5,6) else 1 if value in (3,4) else 0
    if isinstance(value,str):
        return 2 if value in ('ANNUNCIATOR_STATE_MAJOR_FLASHING','ANNUNCIATOR_STATE_MAJOR_ON') else 1 if value in ('ANNUNCIATOR_STATE_MINOR_FLASHING','ANNUNCIATOR_STATE_MINOR_ON') else 0
    return 0

def gauge(value):
    if not isinstance(value,dict): return None
    a,b=value.get('current'),value.get('max')
    return ratio(a/b) if type(a) in (int,float) and type(b) in (int,float) and b>0 else None

def diagnostic(frame):
    s=frame.get('vehicle',{}).get('state',{}); a=frame.get('actor',{}); i=s.get('flight',{}).get('instruments',{}); n=s.get('annunciators',{})
    return 'TACTICAL // '+ ' | '.join(f'{k}: {v if v is not None else "missing"}' for k,v in [('Missile',n.get('misl')),('Proximity',n.get('prox')),('H fuel',i.get('hydrogen_fuel')),('Q fuel',i.get('quantum_fuel')),('Power',s.get('power')),('Oxygen',a.get('vitals',{}).get('oxygen')),('Atmosphere',a.get('environment',{}).get('breathable_atmosphere'))])

FUEL_STARTUP_GRACE=8.0
FUEL_LOW_CONFIRM=2.0
TACTICAL_ALERT_COOLDOWN=20.0

class Tactical:
    def __init__(self):
        self.connection=None; self.ship=None; self.levels={}; self.powered=None; self.atmosphere=None; self.fuel_peaks={}; self.pending=None; self.fuel_power_since=None; self.fuel_ready=False; self.fuel_low_since={}; self.last_alert={}; self.atmosphere_pending=False
    def seat_transition(self):
        self.fuel_power_since=None;self.fuel_ready=False;self.fuel_low_since.clear()
        for key in ('Hydrogen','Quantum'):self.levels.pop(key,None)
    def update(self,frame,cfg,connection=None,ready=True,now=None):
        now=time.monotonic() if now is None else now
        s=frame.get('vehicle',{}).get('state',{}); a=frame.get('actor',{}); ship=s.get('name') or s.get('class_name')
        if connection!=self.connection:
            self.levels.clear(); self.powered=self.atmosphere=None; self.atmosphere_pending=False; self.ship=None; self.connection=connection; self.pending=None; self.fuel_power_since=None; self.fuel_low_since.clear(); self.fuel_ready=False
        if ship!=self.ship:
            for key in ('Missile','Proximity','Hydrogen','Quantum'):self.levels.pop(key,None)
            self.powered=None;self.ship=ship;self.pending=None;self.fuel_power_since=None;self.fuel_low_since.clear();self.fuel_ready=False
        alerts=[]; startup=None
        def emit(key,severity,text):
            # Category, not message wording or indicator flicker, defines a repeat.
            # A more severe condition may interrupt the cooldown once; subsequent
            # same or lower-severity alerts remain suppressed.
            if not cfg.get('warn_'+key,True):return False
            last=self.last_alert.get(key)
            if last is not None and now-last[0]<TACTICAL_ALERT_COOLDOWN and severity<=last[1]:
                return False
            self.last_alert[key]=(now,severity)
            alerts.append(text)
            return True
        def level(key,value,text):
            old=self.levels.get(key,0)
            if value is None:return
            if not value:self.levels[key]=0
            elif value>old and emit(key,value,text):
                self.levels[key]=value
        if ship:
            n=s.get('annunciators',{})
            # Proximity annunciators remain available for diagnostics only.
            if 'misl' in n:
                level('Missile',warning_level(n['misl']),'Missile warning. Incoming threat detected.')
            i=s.get('flight',{}).get('instruments',{})
            p=s.get('power',{}); powered=p.get('powerplants')
            if powered is not True:
                self.fuel_power_since=None; self.fuel_ready=False; self.fuel_low_since.clear()
                for key in ('Hydrogen','Quantum'):self.levels.pop(key,None)
            else:
                if self.fuel_power_since is None:self.fuel_power_since=now
                self.fuel_ready=now-self.fuel_power_since>=FUEL_STARTUP_GRACE
                if self.fuel_ready:
                    for key,field in [('Hydrogen','hydrogen_fuel'),('Quantum','quantum_fuel')]:
                        v=ratio(i.get(field))
                        if v is None:
                            self.fuel_low_since.pop(key,None);continue
                        severity=2 if v<=.10 else 1 if v<=.25 else 0 if v>=.30 else None
                        if not severity:
                            self.fuel_low_since.pop(key,None)
                            level(key,severity,'')
                            continue
                        old=self.levels.get(key,0)
                        if severity<=old:
                            self.fuel_low_since.pop(key,None);continue
                        pending=self.fuel_low_since.get(key)
                        if not pending or pending[0]!=severity:
                            self.fuel_low_since[key]=(severity,now)
                            continue
                        if now-pending[1]>=FUEL_LOW_CONFIRM:
                            level(key,severity,f'{key} fuel '+('critical' if severity==2 else 'low')+f'. {round(v*100)} percent remaining.')
            # Only an observed off-to-on transition; never infer a startup on reconnect.
            if type(powered) is bool:
                if self.powered is False and powered and cfg.get('warn_Startup',True):
                    name=re.sub(r'[^A-Za-z0-9 ]',' ',str(s.get('class_name') or 'ship'))[:48]
                    startup=f'{name}. Power plant online. Wraith standing by, Captain.'
                    if p.get('engines') is True:startup+=' Engines online.'
                    self.pending=(now+12,startup)
                if not powered:self.pending=None
                self.powered=powered
        oxygen=gauge(a.get('vitals',{}).get('oxygen'))
        if oxygen is not None:
            severity=2 if oxygen<=.85 else 1 if oxygen<=.92 else 0 if oxygen>=.95 else None
            level('Oxygen',severity,'Blood oxygen '+('critical' if severity==2 else 'low')+f'. Saturation {round(oxygen*100)} percent.')
        env=a.get('environment',{}); breathable=env.get('breathable_atmosphere')
        if type(breathable) is bool:
            if breathable:self.atmosphere_pending=False
            elif self.atmosphere is True:self.atmosphere_pending=True
            if self.atmosphere_pending and emit('Atmosphere',1,'Atmosphere warning. Outside air is not breathable. Check your helmet.'):
                self.atmosphere_pending=False
            self.atmosphere=breathable
        startup=None
        if self.pending:
            until,line=self.pending
            if now>until or not cfg.get('warn_Startup',True):self.pending=None
            elif ready and not alerts:startup=line;self.pending=None
        return alerts,startup

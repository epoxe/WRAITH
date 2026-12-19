"""Local operational context, observed episodes and conservative trend estimates."""
import time, json, threading, math
from pathlib import Path
from collections import deque
from flight_log import label, num
from ship_alerts import readings
from tactical import gauge

class Autonomy:
    def __init__(self,path):
        self.path=Path(path); self.lock=threading.RLock(); self.events=[]; self.error=None
        try:
            if self.path.exists(): self.events=[e for e in json.loads(self.path.read_text(encoding='utf-8')) if isinstance(e,dict) and isinstance(e.get('kind'),str) and isinstance(e.get('detail'),str) and num(e.get('time'))][-500:]
        except (OSError,ValueError,TypeError): self.error='Episode log unavailable.'
        self.records={}
        for e in self.events:
            if e.get('kind')=='Flight record' and isinstance(e.get('metric'),str) and num(e.get('value')):self.records[e['metric']]=max(self.records.get(e['metric'],0),e['value'])
        self.altitude_next=0; self.mode='Offline'; self.connection=None; self.previous={}; self.series={}; self.last=None; self.next_prediction={}; self.next_recall=0; self.pending=None; self.last_save=0; self.dirty=False; self.threat_until=0; self.start_until=0; self.medical=False; self.medical_clear=None; self.last_recalled=None
    def save(self):
        with self.lock:
            if not self.dirty:return
            try:
                tmp=self.path.with_suffix('.tmp'); tmp.write_text(json.dumps(self.events,ensure_ascii=False),encoding='utf-8'); tmp.replace(self.path); self.dirty=False
            except OSError:self.error='Episode log could not be saved.'
    def record(self,kind,line,loc,ship):
        if kind in ('Location observed','Ship observed'):
            prior=next((e for e in reversed(self.events) if e['kind']==kind),None)
            if prior and prior['detail']==line:return
        self.events.append({'time':int(time.time()),'kind':kind,'detail':line,'location':loc,'ship':ship}); self.events=self.events[-500:]; self.dirty=True
    def context(self):
        with self.lock:return {'mode':self.mode,'recent_observed_events':self.events[-12:]}
    def report(self):
        with self.lock:return '\n'.join(['Operational mode: '+self.mode]+[e['kind']+': '+e['detail'] for e in self.events[-20:]]+([self.error] if self.error else []))
    def trend(self,key,value,now,window=60):
        if not num(value):self.series.pop(key,None);return None
        q=self.series.setdefault(key,deque());
        if q and now-q[-1][0]>3:q.clear()
        if q and key!='balance' and value>q[-1][1]+max(abs(q[-1][1])*.01, .005):q.clear()
        if not q or now-q[-1][0]>=1:q.append((now,value))
        while q and now-q[0][0]>window:q.popleft()
        if len(q)<8 or q[-1][0]-q[0][0]<10:return None
        dt=q[-1][0]-q[0][0]; loss=q[0][1]-q[-1][1]
        steps=[a[1]-b[1] for a,b in zip(q,list(q)[1:])]; falling=sum(x>0 for x in steps); rising=sum(x<0 for x in steps)
        if loss<=0 or falling<4 or rising>falling/3:return None
        return loss/dt
    def update(self,frame,connection,cfg,combat=False,startup=False,ready=True,now=None,fuel_ready=True):
        with self.lock:return self._update(frame,connection,cfg,combat,startup,ready,time.monotonic() if now is None else now,fuel_ready)
    def _update(self,frame,connection,cfg,combat,startup,ready,now,fuel_ready):
        if not frame or connection!=self.connection or (self.last is not None and now-self.last>3):
            self.previous={}; self.series={}; self.pending=None; self.next_prediction={}; self.threat_until=0; self.start_until=0; self.connection=connection; self.medical=False; self.medical_clear=None
        self.last=now
        a=frame.get('actor',{}); ast=a.get('state',{}); s,vals=readings(frame); i=s.get('flight',{}).get('instruments',{}); fs=s.get('flight',{}).get('state',{}); ship=label(s.get('class_name')); locdata=ast.get('location') or {}; loc=' / '.join(filter(None,(label(x) for x in locdata.get('hierarchy',[])))) or None
        hp=vals['Pilot']; oxygen=gauge(a.get('vitals',{}).get('oxygen')); q=s.get('quantum_travel',{}); jump=q.get('state') in (4,'QUANTUM_TRAVEL_STATE_TRAVELING'); speed=i.get('speed'); pilot=ast.get('crew_role') in (1,'ACTOR_CREW_ROLE_PILOT'); landed=fs.get('is_landed'); powered=s.get('power',{}).get('powerplants')
        old=self.previous; identity=s.get('name') or ship; same=bool(identity and identity==old.get('identity'))
        if self.pending and (loc,identity)!=self.pending[2]:self.pending=None
        if jump or old.get('jump')!=jump:
            for key in ('hydrogen','quantum','shields','altitude'):self.series.pop(key,None)
        if not same:
            for key in ('hydrogen','quantum','shields','altitude'):self.series.pop(key,None)
        if combat:self.threat_until=now+25
        if startup or (same and old.get('powered') is False and powered is True):self.start_until=now+12
        if (hp is not None and hp<=.3) or (oxygen is not None and oxygen<=.85):
            self.medical=True; self.medical_clear=None
        elif self.medical:
            # Require sustained recovery, not one noisy or missing reading.
            if hp is not None and hp>=.4 and oxygen is not None and oxygen>=.95:
                if self.medical_clear is None:self.medical_clear=now
                if now-self.medical_clear>=5:self.medical=False
            else:self.medical_clear=None
        if not frame:self.mode='Offline'
        elif self.medical:self.mode='Medical emergency'
        elif now<self.threat_until:self.mode='Combat'
        elif jump:self.mode='Quantum travel'
        elif now<self.start_until:self.mode='Ship startup'
        elif ship and pilot and (landed is False or (num(speed) and speed>1)):self.mode='Routine flight'
        elif num(speed) and speed<=1 or landed is True:self.mode='Stationary'
        else:self.mode='General'
        raw=ast.get('uec_balance'); balance=int(raw) if isinstance(raw,str) and raw.isascii() and raw.isdigit() and len(raw)<=19 else raw
        if type(balance) is not int or not 0<=balance<2**63:balance=None
        d=ast.get('tracked_contract',{}).get('details',{}); cid=d.get('contract_id'); done=d.get('objectives_completed'); total=d.get('objectives_total')
        contract=(cid,done) if cid and type(done) is int else None
        memory=cfg.get('episodic_memory',True)
        if memory:
            def rec(k,line):self.record(k,line,loc,ship)
            if hp is not None and hp<=.2 and old.get('hp') is not None and old['hp']>.2:rec('Critical health',f'Pilot health fell to {hp:.0%}.')
            if balance is not None and old.get('balance') is not None and old['balance']-balance>=250000:rec('Large balance decrease',f'Balance decreased by {old["balance"]-balance:,} aUEC.')
            if contract and old.get('contract') and old['contract'][0]==cid and type(total) is int and total>0 and old['contract'][1]<total<=done:rec('Mission objectives',f'All tracked objectives completed: {label(d.get("title")) or "unnamed contract"}.')
            if old and ((loc and loc!=old.get('loc')) or (ship and not same)):
                past=next((e for e in reversed(self.events) if e['kind'] in ('Critical health','Large balance decrease','Mission objectives') and ((loc and loc!=old.get('loc') and e.get('location')==loc) or (ship and not same and e.get('ship')==ship))),None)
                if past and time.time()-past['time']>=3600 and past!=self.last_recalled:
                    match='at this location' if loc and past.get('location')==loc else 'aboard this ship model'
                    self.pending=(now+45,'I recall an earlier event '+match+'. '+past['detail'],(loc,identity),past)
            if ship and pilot and not jump and (landed is False or (num(speed) and speed>1)):
                g=i.get('g_meter',{}).get('current')
                for metric,v,unit,floor,increment in [('speed',speed,'meters per second',100,50),('G load',abs(g) if num(g) else None,'G',8,.5)]:
                    if num(v) and floor<=v<(1000 if metric=='G load' else 1e7) and v>=self.records.get(metric,0)+increment:
                        self.records[metric]=v;rec('Flight record',f'Observed {metric} milestone: {v:.1f} {unit}.');self.events[-1].update(metric=metric,value=v)
            if loc and loc!=old.get('loc'):rec('Location observed',loc)
            if ship and not same:rec('Ship observed',ship)
        self.previous={'identity':identity,'ship':ship,'loc':loc,'hp':hp,'balance':balance,'contract':contract,'powered':powered,'jump':jump}
        if now-self.last_save>=15:self.save();self.last_save=now
        estimates=[]
        for key,value in [('hydrogen',i.get('hydrogen_fuel') if same and not jump and fuel_ready else None),('quantum',i.get('quantum_fuel') if same and not jump and fuel_ready else None),('shields',vals['Shields'] if same and not jump and s.get('power',{}).get('shield_generators') is True and 'NAV' not in str(s.get('master_mode',{}).get('mode')) else None),('balance',balance)]:
            if not num(value) or value<0 or (key in ('hydrogen','quantum') and value>1):value=None
            rate=self.trend(key,value,now,3600 if key=='balance' else 60)
            if not rate or value is None:continue
            eta=value/rate
            if key in ('hydrogen','quantum') and 30<=eta<=900:estimates.append((key,f'At the observed consumption rate, {key} fuel may last approximately {max(1,round(eta/60))} minutes.'))
            if key=='shields' and 2<=eta<=45:estimates.append((key,'Shield strength is declining rapidly. Consider disengaging.'))
            if key=='balance' and self.series[key][-1][0]-self.series[key][0][0]>=60 and self.series[key][0][1]>0 and value<=.8*self.series[key][0][1]:estimates.append((key,'Your credit balance has fallen at least twenty percent during the observed period.'))
        # Vertical closure rate, not horizontal speed or guessed terrain.
        alt=i.get('radar_altitude') if same and pilot and not jump and landed is False else None
        rate=self.trend('altitude',alt,now)
        vertical=i.get('vertical_speed_indicator')
        if num(alt) and num(vertical) and vertical<0:rate=-vertical
        if rate and num(alt) and 0<alt<500 and rate>10 and alt/rate<12:estimates.append(('altitude','Radar altitude is falling rapidly. Check your descent.'))
        if ready and cfg.get('predictive_warnings',True):
            for key,line in sorted(estimates,key=lambda e: ('oxygen','altitude','shields','hydrogen','quantum','balance').index(e[0])):
                if key=='balance' and self.mode in ('Combat','Medical emergency'):continue
                if key=='altitude' and now<self.altitude_next:continue
                if now>=self.next_prediction.get(key,0):
                    self.next_prediction[key]=now+120
                    if key=='altitude':self.altitude_next=now+1080
                    return ('prediction',line)
        if self.pending and (now>self.pending[0] or not memory):self.pending=None
        if ready and self.pending and self.mode not in ('Combat','Medical emergency','Offline') and now>=self.next_recall:
            _,line,_,self.last_recalled=self.pending;self.pending=None;self.next_recall=now+600;return ('memory',line)

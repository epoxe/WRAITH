"""Persistent flight records and read-only 5.0 navigation events."""
import json, math, time, re, threading
from pathlib import Path

def num(x): return type(x) in (int,float) and math.isfinite(x)
def label(x):
    if isinstance(x,dict): x=x.get('display_name') or x.get('id')
    return re.sub(r'[\x00-\x1f]', ' ', x)[:120] if isinstance(x,str) and x else None

def duration(t):
    t=int(t); return f'{t//3600} hours {(t//60)%60} minutes {t%60} seconds'

class FlightLog:
    def __init__(self,path):
        self.path=Path(path); self.lock=threading.RLock(); self.data={'ships':{},'peaks':[], 'location':None}; self.error=None
        try:
            if self.path.exists(): self.data.update(json.loads(self.path.read_text(encoding='utf-8')))
        except (OSError,ValueError): self.error='Flight log could not be loaded.'
        self.last=None; self.connection=None; self.loc=None; self.jur=None; self.zone=None; self.crime=None; self.jump=False; self.jump_spoken=False; self.jump_since=None; self.jump_details=(False,False); self.jump_missing_since=None; self.contract=None; self.completed=set(); self.pending={}; self.last_save=None; self.peak=None; self.peak_since=None
    def save(self):
        with self.lock:
            try:
                p=self.path.with_suffix('.tmp'); p.write_text(json.dumps(self.data,ensure_ascii=False),encoding='utf-8'); p.replace(self.path)
            except OSError: self.error='Flight log could not be saved.'
    def threshold(self):
        with self.lock:
            peaks=self.data['peaks']; return max(8.,.9*sum(peaks)/len(peaks)) if peaks else 8.
    def seat_transition(self):
        with self.lock:self.last=None;self.peak=self.peak_since=None
    def update(self,frame,connection,ready=True,professional=False,now=None):
        with self.lock: return self._update(frame,connection,ready,professional,time.monotonic() if now is None else now)
    def _update(self,frame,connection,ready,professional,now):
        if connection!=self.connection or not frame:
            self.last=None; self.loc=self.jur=self.zone=self.crime=self.contract=None; self.jump=self.jump_spoken=False; self.jump_since=self.jump_missing_since=None; self.jump_details=(False,False); self.pending.clear(); self.peak=self.peak_since=None; self.connection=connection
        a=frame.get('actor',{}).get('state',{}); s=frame.get('vehicle',{}).get('state',{}); f=s.get('flight',{}); i=f.get('instruments',{}); q=s.get('quantum_travel',{}); traveling=q.get('state') in (4,'QUANTUM_TRAVEL_STATE_TRAVELING')
        def note(key,line): self.pending[key]=(now+30,line)
        if a:
            if label(a.get("player_name")):self.data["player_handle"]=label(a["player_name"])
            loc=a.get('location')
            if isinstance(loc,dict):
                names=[label(x) for x in loc.get('hierarchy',[])]; names=[x for x in names if x]
                if names: self.loc=' / '.join(names); self.data['location']=self.loc
                else: self.loc=None
                jur=label(loc.get('jurisdiction')); zone=loc.get('armistice_zone',False)
                if jur and jur!=self.jur: note('jurisdiction',f'Entering {jur} jurisdiction. Local laws apply, Captain.')
                elif not jur and self.jur: note('jurisdiction','Leaving reported jurisdiction. Legal coverage is unknown.')
                if zone is True and self.zone is not True: note('zone','Armistice zone detected. Local restrictions apply.')
                self.jur=jur; self.zone=zone
            else: self.loc=None
            c=a.get('crime_stat')
            if type(c) is int and 0<=c<=100:
                if self.crime is not None and c!=self.crime:
                    line=f'CrimeStat {"increased" if c>self.crime else "decreased"} to level {c}.' if c else 'CrimeStat cleared.'
                    if not professional: line+=' '+('Diplomacy remains a struggle.' if c>self.crime else 'A rare improvement in our reputation.')
                    note('crime',line)
                self.crime=c
            d=a.get('tracked_contract',{}).get('details',{}); cid=d.get('contract_id'); done=d.get('objectives_completed',0); total=d.get('objectives_total',0)
            if cid and type(done) is int and type(total) is int and total>0:
                if self.contract and self.contract[0]==cid and self.contract[1]<total<=done and cid not in self.completed:
                    self.completed.add(cid); note('mission',f'All tracked objectives completed for {label(d.get("title")) or "the mission"}. '+('Excellent work, Captain.' if professional else 'A surprisingly competent performance, Captain.'))
                self.contract=(cid,done)
            else: self.contract=None
        else: self.loc=None
        # Travel state, not named destination, is the trigger. Allow a short
        # window for destination/ETA and keep the notice while the jump is active.
        state=q.get('state')
        if traveling:
            self.jump_missing_since=None
            if not self.jump:
                self.jump=True;self.jump_since=now;self.jump_spoken=False;self.jump_details=(False,False)
            dest=label(q.get('destination')); eta=q.get('eta_seconds')
            has_eta=num(eta) and eta>=0
            if not self.jump_spoken:
                if (dest and has_eta) or now-self.jump_since>=2 or 'quantum' in self.pending:
                    line=f'Quantum transit to {dest} initiated.' if dest else 'Quantum transit initiated. Destination not reported.'
                    line+=(' Estimated arrival in '+duration(round(eta))+'.') if has_eta else ' Arrival estimate unavailable.'
                    self.pending['quantum']=(float('inf'),line)
            elif (dest and not self.jump_details[0]) or (has_eta and not self.jump_details[1]):
                line='Quantum update.'
                if dest and not self.jump_details[0]:line+=f' Destination {dest}.'
                if has_eta and not self.jump_details[1]:line+=' Estimated arrival in '+duration(round(eta))+'.'
                self.pending['quantum']=(float('inf'),line)
            else:self.pending.pop('quantum',None)
        elif self.jump:
            # A momentary absent field is not evidence of a completed jump.
            explicit=state in (1,2,3,5,'QUANTUM_TRAVEL_STATE_OFF','QUANTUM_TRAVEL_STATE_IDLE','QUANTUM_TRAVEL_STATE_ALIGNING','QUANTUM_TRAVEL_STATE_COOLDOWN')
            if self.jump_missing_since is None:self.jump_missing_since=now
            if explicit or now-self.jump_missing_since>=3:
                self.jump=self.jump_spoken=False;self.jump_since=self.jump_missing_since=None;self.jump_details=(False,False)
                self.pending.pop('quantum',None)
        model=label(s.get('class_name')); ship=s.get('type') in (1,'VEHICLE_TYPE_SPACESHIP')
        pilot=a.get('crew_role') in (1,'ACTOR_CREW_ROLE_PILOT'); aboard=bool(model and ship and a.get('crew_role') in (1,2,3,'ACTOR_CREW_ROLE_PILOT','ACTOR_CREW_ROLE_GUNNER','ACTOR_CREW_ROLE_CREW'))
        speed=i.get('speed'); landed=f.get('state',{}).get('is_landed') if 'state' in f else None
        flying=aboard and pilot and (traveling or landed is False or (landed is None and num(speed) and speed>1))
        key=(model,aboard,flying)
        dt=now-self.last[0] if self.last and self.last[1]==key else 0
        if self.last and self.last[1]!=key: self.peak=self.peak_since=None
        self.last=(now,key)
        if aboard:
            row=self.data['ships'].setdefault(model,{'aboard':0.,'flight':0.,'speed':None,'positive':None,'negative':None})
            if 0<dt<=1: row['aboard']+=dt; row['flight']+=dt if flying else 0
            g=i.get('g_meter',{}).get('current')
            if flying:
                if not traveling and num(speed) and 0<=speed<1e7: row['speed']=max(row['speed'] or 0,speed)
                if not traveling and num(g) and abs(g)<1000:
                    k='positive' if g>=0 else 'negative'; old=row[k]; row[k]=g if old is None else (max(old,g) if g>=0 else min(old,g))
                    if abs(g)>=5:
                        if self.peak is None: self.peak=abs(g); self.peak_since=now
                        else: self.peak=max(self.peak,abs(g))
                    elif self.peak is not None and abs(g)<3.5:
                        if now-self.peak_since>=.4: self.data['peaks']=(self.data['peaks']+[self.peak])[-100:]
                        self.peak=self.peak_since=None
                else: self.peak=self.peak_since=None
            else: self.peak=self.peak_since=None
        else: self.peak=self.peak_since=None
        if self.last_save is None or now-self.last_save>=15: self.save(); self.last_save=now
        for k,(until,line) in list(self.pending.items()):
            if now>until: del self.pending[k]
        if ready:
            for k in ('quantum','crime','zone','jurisdiction','mission'):
                if k in self.pending:
                    # Never speak stale ETA for a temporarily missing quantum field.
                    if k=='quantum':
                        if not traveling:continue
                        self.jump_spoken=True
                        self.jump_details=(self.jump_details[0] or bool(label(q.get('destination'))), self.jump_details[1] or (num(q.get('eta_seconds')) and q['eta_seconds']>=0))
                    return self.pending.pop(k)[1]
    def location(self):
        with self.lock:
            if self.loc: return 'Current reported location: '+self.loc+'.'
            return 'Current location unavailable.'+(' Last known location: '+self.data['location']+'.' if self.data['location'] else '')
    def report(self):
        with self.lock:
            rows=self.data['ships']; lines=['Total flight time: '+duration(sum(r['flight'] for r in rows.values()))+'.']
            for model,r in sorted(rows.items()):
                lines.append(f'{model}: aboard {duration(r["aboard"])}, piloting {duration(r["flight"])}; speed {r["speed"] if r["speed"] is not None else "unavailable"} meters per second; positive G {r["positive"]}; negative G {r["negative"]}.')
            if self.data.get('player_handle'):lines.append('Last reported player handle: '+self.data['player_handle'])
            peaks=self.data['peaks']; lines.append(f'High G commentary threshold {self.threshold():.1f} G. Learned from {len(peaks)} completed maneuvers.')
            if self.error: lines.append(self.error)
            return '\n'.join(lines)

"""Local flight commentary. Never sends control input."""
import math,random,re,time
from ship_alerts import dashboard,readings

def instruments(frame):
    ship=frame.get('vehicle',{}).get('state',{})
    bpm=frame.get('actor',{}).get('vitals',{}).get('heart_rate')
    g=ship.get('flight',{}).get('instruments',{}).get('g_meter',{}).get('current')
    def valid(x):return type(x) in (int,float) and math.isfinite(x)
    return (bpm if valid(bpm) and 0<=bpm<=999 else None,g if valid(g) and abs(g)<1000 else None)

def panel(frame):
    shield,hull,hp,money=dashboard(frame)
    bpm,g=instruments(frame)
    return shield,hull,hp,('—' if bpm is None else f'{bpm:.0f} BPM'),('—' if g is None else f'{g:.1f} G'),money

def report(frame):
    bpm,g=instruments(frame)
    return ('Pilot heart rate unavailable.' if bpm is None else f'Pilot heart rate {bpm:.0f} beats per minute.')+' '+('G meter unavailable.' if g is None else f'Current load {g:.1f} gees.')

class Flight:
    def __init__(self,rng=None,threshold=None):
        self.rng=rng or random.Random();self.threshold=threshold or (lambda:5.)
        self.ship=None;self.candidate=None;self.since=0;self.high=False
        self.pull=None;self.peak=0.;self.next_line=0.;self.last=None
        self.pending=None;self.quiet_until=0;self.peak_ship=None
    def update(self,frame,allowed=True,danger=False,professional=False,now=None):
        now=time.monotonic() if now is None else now
        state,values=readings(frame)
        ident=state.get('name') or state.get('class_name')
        if danger:self.quiet_until=now+15
        if not state:
            self.candidate=self.pending=self.pull=None;self.high=False
            return
        if ident and ident!=self.peak_ship:
            self.peak=0.;self.peak_ship=ident
        if ident!=self.candidate:
            self.candidate=ident;self.since=now;self.pull=None;self.high=False;self.pending=None
        if ident and ident!=self.ship and now-self.since>=1.5:
            self.ship=ident
            label=re.sub(r'_\d+$','',str(state.get('class_name') or ident)).split('_')
            if len(label)>1 and label[0].isupper():label=label[1:]
            model=re.sub('[^a-zA-Z0-9 ]','', ' '.join(label))[:36] or 'ship'
            if not self.high and not self.pending:self.pending=('ship',now+7,model)
        _,g=instruments(frame)
        if g is None or abs(g)<3.5:
            self.high=False;self.pull=None
            # Keep a completed maneuver pending briefly for a quiet playback window.
        elif abs(g)>=self.threshold():
            self.peak=max(self.peak,abs(g))
            if self.pull is None:self.pull=now
            if not self.high and now-self.pull>=.4:
                self.high=True;self.pending=('pull',now+12,abs(g))
        elif not self.high:self.pull=None
        if g is not None:self.peak=max(self.peak,abs(g))
        if not self.pending:return
        kind,until,model=self.pending
        if kind=='pull' and g is not None and self.high:
            model=max(model,abs(g));self.pending=(kind,until,model)
        if now>until or now<self.quiet_until or now<self.next_line or any(values[k] is not None and values[k]<=.3 for k in ('Hull','Pilot')):
            self.pending=None;return
        if not allowed:return
        self.pending=None
        if kind!='pull' and self.rng.random()>.75:return
        if kind=='pull':
            lines=[f'{model:.1f} gees. Your internal organs have filed a formal complaint.', 'Gravity is not a personal enemy, Captain.', 'A fascinating experiment in rearranging the human anatomy.', 'I see we have elected to die with enthusiasm.', 'Inertia remains undefeated. Do carry on.']
            if professional:lines=[f'High acceleration. {model:.1f} gees.']
        else:
            lines=[f'The {model}. What are we taking her out for today?',f'A {model}, Captain? Should I prepare for work or poor decisions?',f'{model} systems online. Where are we headed?']
            if professional:lines=[f'{model} detected. What is our mission?']
        self.last=self.rng.choice([line for line in lines if line!=self.last] or lines)
        self.next_line=now+90
        return kind,self.last

def link_status(frame):
    if 'vehicle' not in frame:return 'LIVE | PILOT ONLY' if frame else 'WAITING'
    if not frame['vehicle'].get('state'):return 'LIVE | NO SHIP STATE'
    shield,hull=dashboard(frame)[:2]
    return 'LIVE | PARTIAL SHIP' if '—' in (shield,hull) else 'LIVE | SHIP'

def diagnose(frame,receiver):
    state,values=readings(frame)
    lines=[link_status(frame)]
    if receiver.missing_fields:lines.append('Schema missing '+', '.join(receiver.missing_fields))
    if not state:
        lines.append('No recent ship state.' if receiver.seen_state else 'No ship state received this connection.')
        lines.append('Check from the pilot seat with ship power on.')
    else:
        lines.append('Model '+str(state.get('class_name','unknown')))
        for key,raw in [('Shields',state.get('shields',{}).get('level')),('Hull',state.get('health'))]:
            lines.append(key+' '+('missing' if raw is None else 'invalid '+str(raw)[:32] if values[key] is None else f'{values[key]:.0%}'))
        lines.append('G meter '+('missing or invalid' if instruments(frame)[1] is None else 'received'))
    return ' | '.join(lines)

"""Read-only pilot and balance reactions, with reconnect-safe baselines."""
import random,time
from flight_events import instruments
from ship_alerts import readings

class Engagement:
    def __init__(self,rng=None):
        self.rng=rng or random.Random(); self.connection=None; self.reset()
    def reset(self):
        self.balance=None; self.gain=0; self.changed=0; self.started=0; self.low=None; self.stress=None; self.stressed=False; self.pending={}; self.next_line=0
    def update(self,frame,cfg,ready=True,professional=False,now=None,connection=None):
        now=time.monotonic() if now is None else now
        if not frame or connection!=self.connection:
            self.reset(); self.connection=connection
        bpm,_=instruments(frame); hp=readings(frame)[1]['Pilot']
        raw=frame.get('actor',{}).get('state',{}).get('uec_balance')
        if isinstance(raw,str) and raw.isascii() and raw.isdigit() and len(raw)<=19:raw=int(raw)
        if not cfg.get('engage_profit',True) or type(raw) is not int or not 0<=raw<2**63:
            self.balance=None;self.gain=0;self.pending.pop('profit',None)
        else:
            if self.balance is not None and raw>self.balance:
                if not self.gain:self.started=now
                self.gain+=raw-self.balance;self.changed=now
            self.balance=raw
            if self.gain and (now-self.changed>=2 or now-self.started>=8):
                amount=self.gain;self.gain=0
                if amount>=1000:
                    old=self.pending.get('profit');amount+=old[2] if old else 0
                    self.pending['profit']=(now+60,None,amount)
        if not cfg.get('engage_stress',True) or bpm is None:
            self.stress=None;self.stressed=False;self.pending.pop('stress',None)
        elif bpm<110:
            self.stress=None;self.stressed=False;self.pending.pop('stress',None)
        elif bpm>=130 and not self.stressed:
            if self.stress is None:self.stress=now
            if now-self.stress>=8:
                self.stressed=True;self.pending['stress']=(now+20,bpm,0)
        elif not self.stressed:self.stress=None
        if not cfg.get('engage_recovery',True) or hp is None or hp<=0:
            self.low=None;self.pending.pop('recovery',None)
        elif hp<=.85:
            self.low=hp if self.low is None else min(self.low,hp);self.pending.pop('recovery',None)
        elif self.low is not None and hp>=.95 and hp-self.low>=.10:
            self.low=None;self.pending['recovery']=(now+45,hp,0)
        for k,v in list(self.pending.items()):
            if now>v[0]:del self.pending[k]
        if not ready or now<self.next_line or (hp is not None and hp<=.3):return
        for k in ('recovery','stress','profit'):
            if k not in self.pending:continue
            _,value,amount=self.pending.pop(k);self.next_line=now+45
            if k=='recovery':
                base=f'Pilot health restored to {hp:.0%}.'; lines=['Excellent. I was not looking forward to finding a replacement.','You appear to be less dead. Splendid.']
            elif k=='stress':
                base=f'Pilot heart rate elevated, {bpm:.0f} beats per minute.';lines=['Is that excitement or another terrible decision?','Your pulse suggests we are having an interesting day.']
            else:
                base=f'{amount:,} credits received.'
                lines=(['A million reasons to be cheerful. How unsettling.','Captain, we are almost respectable.'] if amount>=1000000 else ['Now that is a profitable development.','The treasury approves, Captain.'] if amount>=100000 else ['We are marginally less impoverished.','A small victory for capitalism.'])
            return ('profit_big' if k=='profit' and amount>=100000 else k,base+('' if professional else ' '+self.rng.choice(lines)))

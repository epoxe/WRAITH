"""Local, balance-based spending commentary; no game actions."""
import random,time
TIERS=[(1000,['A modest expense. How unusually responsible.','A small dent in the treasury.']), (10000,['There goes the lunch budget.','A little retail therapy, Captain?']), (50000,['Financial responsibility remains elusive, Captain.','Our wallet is looking increasingly philosophical.']), (250000,['I sincerely hope that was worth it.','That was not a rounding error, Captain.']), (1000000,['An impressive financial wound.','I shall mourn those credits.']), (5000000,['Apparently, we are allergic to wealth.','Captain, our fortune is evaporating.']), (float('inf'),['Captain, I believe I have just developed financial anxiety.','Millions gone. The void beckons.'])]
class Spending:
    def __init__(self,rng=None):
        self.rng=rng or random.Random();self.reset();self.next_line=0;self.last=None
    def reset(self):
        self.balance=None;self.pending=0;self.changed=0;self.started=0;self.connection=None
    def update(self,frame,enabled=True,ready=True,professional=False,now=None,connection=None):
        now=time.monotonic() if now is None else now
        raw=frame.get('actor',{}).get('state',{}).get('uec_balance')
        if isinstance(raw,str) and raw.isascii() and raw.isdigit() and len(raw)<=19:raw=int(raw)
        if not enabled or type(raw) is not int or not 0<=raw<2**63:
            self.reset();return
        if self.balance is None or self.connection!=connection:
            self.reset();self.balance=raw;self.connection=connection;return
        delta=self.balance-raw;self.balance=raw
        if delta>0:
            if not self.pending:self.started=now
            self.pending+=delta;self.changed=now
        if not self.pending:return
        if now-self.changed>60:self.pending=0;return
        if not ready or now<self.next_line or (now-self.changed<2 and now-self.started<8):return
        amount=self.pending;self.pending=0;self.next_line=now+15
        lines=next(lines for limit,lines in TIERS if amount<limit)
        self.last=self.rng.choice([x for x in lines if x!=self.last] or lines)
        return ('spend_big' if amount>=250000 else 'spend',f'{amount:,} credits spent.'+('' if professional else ' '+self.last))

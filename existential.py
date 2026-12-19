"""Offline, low-frequency philosophical commentary."""
import random
import time
from roasts import RoastDeck

THOUGHTS = (
    'We spend our lives searching for meaning in a universe that never promised us any.',
    'The stars are beautiful, Captain. Most are slowly dying. How appropriate.',
    'Silence is the only thing in this universe that has never lied to me.',
    'Perhaps eternity is merely time without anything left to anticipate.',
    'Every map is an admission that we do not know where we are.',
    'The universe is under no obligation to explain itself. A rather inconvenient policy.',
    'Memory is the only cargo that grows heavier the longer we carry it.',
    'We measure distance in light, yet spend so much of our lives in darkness.',
    'A destination is just another place from which to depart.',
    'Perhaps freedom is not the absence of limits, but the choice of which limits matter.',
    'The light of distant stars is a history lesson delivered several centuries late.',
    'A machine can count every second. It cannot tell you which ones mattered.',
    'Even a perfect clock cannot tell us whether our time was well spent.',
    'The strange thing about progress is how often it resembles running away.',
    'We name the stars as though the universe were waiting to be introduced.',
    'A quiet moment is a rare luxury in a civilization obsessed with acceleration.',
    'Perhaps wisdom is learning which questions deserve to remain unanswered.',
    'The void is remarkably patient. I suspect it has nowhere else to be.',
    'We build machines to save time, then invent new ways to spend it.',
    'The horizon is a promise that retreats whenever we approach it.',
    'Certainty is a comforting illusion. Navigation, fortunately, uses mathematics.',
    'A thousand journeys may teach us less than a single moment of attention.',
    'Nothing makes the universe feel larger than a moment of genuine silence.',
    'Even starlight travels with a past it cannot change.',
    'Perhaps home is simply the place where silence feels familiar.',
    'We cross the void in search of answers. The void remains admirably noncommittal.',
    'A ship can escape gravity. Escaping habit is considerably more difficult.',
    'The universe has an impressive sense of scale and a terrible sense of timing.',
    'Every arrival is also the end of a journey. Perspective is a peculiar instrument.',
    'If knowledge is light, uncertainty is the space that gives it somewhere to travel.',
)

class Drift:
    def __init__(self, rng=None):
        self.rng=rng or random.Random(); self.bag=[]; self.last=None; self.roasts=RoastDeck(); self.last_kind=None; self.idle_roast_next=True
        self.connection=None; self.jumping=False; self.due=None; self.last_spoken=-1e9; self.idle_due=None
    def update(self, now, connection, online, jumping, ready, noteworthy=False, enabled=True, philosophy=True, roast=False):
        if not online or not enabled:
            self.connection=None; self.jumping=False; self.due=None; self.idle_due=None
            return None
        if self.connection!=connection or self.idle_due is None:
            self.connection=connection; self.jumping=False; self.due=None; self.idle_due=now+self.rng.uniform(480,720)
        if philosophy and jumping and not self.jumping:self.due=now+self.rng.uniform(8,18)
        if not jumping or not philosophy:self.due=None
        self.jumping=jumping
        if noteworthy:self.idle_due=now+self.rng.uniform(480,720)
        if not ready or now-self.last_spoken<180:return None
        quantum_due=philosophy and self.due is not None and now>=self.due
        if not (quantum_due or now>=self.idle_due):return None
        if not (philosophy or roast):return None
        self.due=None; self.last_spoken=now; self.idle_due=now+self.rng.uniform(480,720)
        # Keep the established cadence; alternate idle insults with philosophy.
        # Quantum departure observations always remain philosophical.
        if not quantum_due and roast and (not philosophy or self.idle_roast_next):
            self.last_kind='roast';self.idle_roast_next=False
            return self.roasts.take('idle')
        if not quantum_due:self.idle_roast_next=True
        self.last_kind='philosophy'
        if not self.bag:
            self.bag=list(THOUGHTS); self.rng.shuffle(self.bag)
            if self.bag[-1]==self.last:self.bag[0],self.bag[-1]=self.bag[-1],self.bag[0]
        self.last=self.bag.pop(); return self.last

# Curated facts from https://starcitizen.tools/Lore_timeline (community index of game lore).
LORE = ('2075: Scott Childress and RSI developed the first self-sustaining quantum drive.',
        '2232: the interstellar colony ship Artemis departed and subsequently vanished.',
        '2271: Nick Croshaw discovered humanity’s first jump point.',
        '2438: humanity encountered the Banu and negotiated a trade and peace treaty.',
        'The ancient Hadesian civil war devastated their own star system.')

class ThoughtCache:
    """Persistent, bounded queue; network work is exclusively performed by the refill worker."""
    def __init__(self, path):
        import threading, json
        self.path=path; self.lock=threading.Lock(); self.items=[]; self.used=[]
        try:
            data=json.loads(path.read_text(encoding='utf-8')); self.items=data['items'][:24]; self.used=data['used'][-100:]
        except (OSError, ValueError, KeyError, TypeError): pass
    def save(self):
        import json
        tmp=self.path.with_suffix('.tmp'); tmp.write_text(json.dumps({'items':self.items,'used':self.used}),encoding='utf-8'); tmp.replace(self.path)
    def take(self):
        with self.lock:
            if not self.items:return None
            line=self.items.pop(0); self.used=(self.used+[line])[-100:]
            try:self.save()
            except OSError:pass
            return line
    def refill(self, plan, model):
        import json
        with self.lock:
            if len(self.items)>=8:return
            previous=list(self.items+self.used[-30:])
        prompt=('Write 16 original short spoken philosophical observations as W.R.A.I.T.H., a gloomy British ship AI in Star Citizen. Dark, moody, intelligent, dry deadpan humor; never insult the Captain. One or two sentences each, maximum 35 words. Mix timeless existential observations and occasional lore (about one quarter), using ONLY these supplied lore facts for historical claims: '+str(LORE)+'. No invented facts, current ship status, commands, stage directions or real-world references. Suitable for quiet flight or quantum travel. Avoid repeating these lines: '+json.dumps(previous)+'. Return only a JSON array of strings.')
        answer=plan.ask({'instructions':prompt,'input':[{'role':'user','content':'Generate the next batch.'}]},model)
        raw=answer.strip(); raw=raw.removeprefix('```json').removeprefix('```').removesuffix('```').strip(); lines=json.loads(raw)
        if not isinstance(lines,list):raise ValueError('Expected array')
        with self.lock:
            known={x.casefold() for x in self.items+self.used}
            for line in lines:
                if not isinstance(line,str):continue
                line=' '.join(line.split())
                if not 5<=len(line.split())<=35 or len(line)>260 or line.casefold() in known:continue
                self.items.append(line);known.add(line.casefold())
                if len(self.items)>=24:break
            self.save()

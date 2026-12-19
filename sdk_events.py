"""Read-only awareness based on the official 5.0.4 descriptor."""
import time
from roasts import RoastDeck
from ship_alerts import ratio
class Awareness:
    def __init__(self):
        self.connection=None; self.previous={}; self.pending=[]; self.downed=False; self.bad_since=None; self.server_warned=False; self.last_server_warning=float("-inf"); self.deadlines=set()
        self.dead=False; self.roasts=RoastDeck(); self.hull_previous=None; self.seat_grace_until=0.; self.reaction=None
    def update(self,frame,events,connection,ready=True,professional=False,now=None,roast=True):
        now=time.monotonic() if now is None else now
        if connection!=self.connection:
            last=self.last_server_warning; deck=self.roasts; self.__init__();self.last_server_warning=last;self.connection=connection;self.roasts=deck
        if not frame:
            self.hull_previous=None
            self.bad_since=None
        if not frame and not events:return None
        def note(line):self.pending.append((now+20,line))
        a=frame.get('actor',{}); state=a.get('state',{}); game=frame.get('game',{}); v=frame.get('vehicle',{}).get('state',{}); i=v.get('flight',{}).get('instruments',{})
        for event in events:
            kind=event.get('type','')
            if kind in ('GAME_EVENT_TYPE_ACTOR_ENTER_SEAT','GAME_EVENT_TYPE_ACTOR_LEAVE_SEAT','GAME_EVENT_TYPE_ACTOR_RESPAWN','GAME_EVENT_TYPE_ACTOR_SPAWN'):
                self.hull_previous=None; self.seat_grace_until=now+2
            if kind=='GAME_EVENT_TYPE_ACTOR_DOWNED':
                if not self.dead:
                    self.downed=True;note('Pilot incapacitated. Medical assistance required.')
            elif kind=='GAME_EVENT_TYPE_ACTOR_ENTER_SEAT':note('Seat occupied.')
            elif kind=='GAME_EVENT_TYPE_ACTOR_LEAVE_SEAT':note('Seat vacated.')
            elif kind=='GAME_EVENT_TYPE_ACTOR_DEAD':
                if not self.dead:
                    self.dead=True;self.downed=True;self.hull_previous=None
                    # Explicit death is stronger evidence than a zero-hull observation.
                    self.reaction=(now+45,'death')
                    self.pending=[x for x in self.pending if x[1]!='Pilot incapacitated. Medical assistance required.']
            elif kind in ('GAME_EVENT_TYPE_ACTOR_RESPAWN','GAME_EVENT_TYPE_ACTOR_SPAWN'):
                self.downed=False;self.dead=False
                if kind.endswith('RESPAWN'):note('Welcome back, Captain.')
        # Zero is an explicit optional SDK field, not a missing/default value.
        # No ship-destroyed event or unique vehicle ID exists in this descriptor.
        # Require a fresh positive-to-zero transition on the same named class.
        identity=(v.get('class_name'),v.get('name'))
        hull=ratio(v.get('health'))
        if not self.dead and game.get('state') in (None,'GAME_STATE_IN_GAME') and now>=self.seat_grace_until and any(identity) and hull is not None:
            previous=self.hull_previous
            if previous is not None and previous[0]==identity and now-previous[2]<3 and previous[1]>0 and hull==0 and roast and not professional and not (self.reaction and self.reaction[1]=='death'):
                self.reaction=(now+45,'hull')
            self.hull_previous=(identity,hull,now)
        else:
            self.hull_previous=None
        if self.reaction and self.reaction[0]<now:self.reaction=None
        def change(key,value,line,initial=False):
            if value is None:return
            old=self.previous.get(key);self.previous[key]=value
            if value!=old and (old is not None or initial) and line:note(line)
        op=state.get('operator_mode'); mode=str(op).removeprefix('ACTOR_OPERATOR_MODE_').lower().replace('_',' ')
        change('operator',op,f'{mode.capitalize()} operator mode active.' if mode in ('mining','salvage','scanning','refuel','turret','missile','flight','combat','quantum navigation') else None)
        intox=a.get('vitals',{}).get('intoxication_level');change('intox',intox,('Intoxication level '+str(intox)+'.' if professional else 'Intoxication detected. Your judgment may be even more questionable than usual.') if intox else 'Intoxication cleared.',initial=bool(intox))
        gs=game.get('state');change('game',gs,{'GAME_STATE_LOADING':'Loading game session.','GAME_STATE_FRONT_END':'Main menu detected.','GAME_STATE_IN_GAME':'Game session active.'}.get(gs))
        boost=i.get('boost',{}).get('reserves'); low=boost<=.15 if isinstance(boost,(float,int)) else None
        change('boost',low,'Boost reserves low.' if low else None,initial=bool(low))
        d=state.get('tracked_contract',{}).get('details',{}); end=d.get('ends_at_unix_ms'); clock=frame.get('header',{}).get('game_time_unix_ms')
        if end and clock:
            try:
                seconds=(int(end)-int(clock))/1000
                for threshold in (60,300):
                    key=(d.get('contract_id'),end,threshold)
                    if 0<seconds<=threshold and key not in self.deadlines:
                        self.deadlines.update((d.get('contract_id'),end,t) for t in (60,300) if t>=threshold);note(f'Mission deadline in approximately {max(1,round(seconds))} seconds.');break
            except (ValueError,TypeError):pass
        fps=game.get('debug',{}).get('server',{}).get('fps')
        if isinstance(fps,(float,int)) and 0<fps<10:
            if self.bad_since is None:self.bad_since=now
            if now-self.bad_since>=15 and now-self.last_server_warning>=3600 and ready and not self.pending and not self.reaction:
                self.last_server_warning=now;return "Server performance degraded. Reported server frame rate below ten."
        else:self.bad_since=None;self.server_warned=False
        self.pending=[x for x in self.pending[-20:] if x[0]>=now]
        if ready and self.reaction:
            _,kind=self.reaction;self.reaction=None
            if kind=='death':
                return self.roasts.take(kind) if roast and not professional else ('Pilot death detected.' if professional else 'Pilot deceased. An unfortunate interruption, Captain.')
            if roast and not professional:return self.roasts.take(kind)
        if ready and self.pending:return self.pending.pop(0)[1]

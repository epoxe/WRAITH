"""Read-only reports and rate-limited advisories using SDK 5.0.4 fields."""
import time

def get(d,*keys):
    for k in keys:
        if not isinstance(d,dict): return None
        d=d.get(k)
    return d

def enum(v):
    return str(v).replace('VEHICLE_COMPONENT_DEPLOYMENT_STATE_','').replace('VEHICLE_MASTER_MODE_','').replace('QUANTUM_TRAVEL_STATE_','').replace('ACTOR_CREW_ROLE_','').replace('ACTOR_LOCOMOTION_STATE_','').replace('DOOR_OPEN_STATE_','').replace('DOOR_LOCK_STATE_','').lower().replace('_',' ')

def report(s,kind):
    v=get(s,'vehicle','state') or {}; a=get(s,'actor','state') or {}; f=v.get('flight',{}); i=f.get('instruments',{}); w=s.get('weapons',{}); out=[]
    def add(label,value,unit=''):
        if value is not None: out.append(f'{label}: {value}{unit}')
    def fields(d,items):
        for key,label,unit in items: add(label,d.get(key),unit)
    if kind in ('combat readiness','preflight report'):
        for key,val in v.get('power',{}).items(): add(key.replace('_',' '),'powered' if val else 'off')
        shield=get(v,'shields','level'); add('shields',round(shield*100) if shield is not None else None,'%')
        add('weapon preset',w.get('preset_name'))
        for gun in w.get('weapons',[]): add(gun.get('name','weapon'),('powered' if gun.get('is_powered',False) else 'unpowered')+', '+('ready' if gun.get('ready_to_fire',False) else 'not ready')+', '+('in preset' if gun.get('contained_in_preset',False) else 'outside preset'))
        for pod in w.get('countermeasures',[]): add(str(pod.get('type','unknown')).replace('COUNTERMEASURE_TYPE_','').lower(),pod.get('amount',0))
    if kind in ('landing report','preflight report','flight configuration'):
        gear=get(f,'state','gear'); add('gear',enum(gear) if gear is not None else None)
        fields(i,[('radar_altitude','radar altitude',' m'),('vertical_speed_indicator','vertical speed',' m/s')])
        for key,val in f.get('settings',{}).items():
            if isinstance(val,dict) and val.get('enabled'): add(key.replace('ifcs_','').replace('_',' '),'active' if val.get('active') else 'inactive')
    if kind=='environment report':
        e=get(s,'actor','environment') or {}; vit=get(s,'actor','vitals') or {}
        fields(e,[('external_temperature','external temperature',' C'),('ambient_radiation_rate','radiation rate','')]); fields(vit,[('gravity','gravity',' G'),('pressure','pressure',' atm')]); add('body temperature',get(vit,'body_temperature','current'),' C')
        if e: add('atmosphere','breathable' if e.get('breathable_atmosphere') else 'not breathable')
    if kind=='ship security':
        for key,val in v.get('doors',{}).items(): add(key.replace('_',' '),enum(val))
        m=v.get('master_mode',{}); add('master mode',enum(m['mode']) if 'mode' in m else None)
        if m: add('mode transition','complete' if m.get('spooled') else 'in progress')
    if kind=='crew report':
        for key in ('locomotion','crew_role','seat_name'): add(key.replace('_',' '),enum(a[key]) if key in a else None)
        loc=a.get('location'); add('armistice zone',('inside' if loc.get('armistice_zone') else 'outside') if loc is not None else None)
    if kind=='quantum report':
        q=v.get('quantum_travel',{}); add('quantum state',enum(q['state']) if 'state' in q else None)
        for key in ('spool_ratio','calibration_ratio'):
            if q: add(key.replace('_ratio',''),round(q.get(key,0)*100),'%')
        add('destination',get(q,'destination','display_name')); fields(q,[('eta_seconds','ETA',' seconds'),('remaining_distance_m','distance remaining',' m')])
    if kind=='server diagnostics':
        d=get(s,'game','debug') or {}; fields(d,[('fps','client FPS',''),('gpu_ms','GPU frame time',' ms')]); fields(d.get('vram',{}),[('used_mb','VRAM used',' MiB'),('budget_mb','VRAM budget',' MiB')]); fields(d.get('network',{}),[('ping_ms','ping',' ms'),('packet_loss_percent','packet loss','%')]); fields(d.get('server',{}),[('fps','server FPS',''),('hitch_count','server hitches','')])
    return '. '.join(out)+'.' if out else 'No current telemetry available for this report, Captain.'

COMMANDS=('combat readiness','preflight report','landing report','flight configuration','environment report','ship security','crew report','quantum report','server diagnostics')
class Advisory:
    def __init__(self): self.altitude_next=0; self.last={}; self.zone=None; self.generation=None
    def update(self,s,generation,ready,now=None):
        now=time.monotonic() if now is None else now
        if generation!=self.generation or not s: self.last.clear(); self.zone=None; self.generation=generation
        if not s:return None
        loc=get(s,'actor','state','location'); zone=loc.get('armistice_zone',False) if loc is not None else None
        candidates=[]
        if zone is not None and self.zone is not None and zone!=self.zone: candidates.append(('zone','Entering armistice zone.' if zone else 'Leaving armistice zone.'))
        if zone is not None and (ready or self.zone is None):self.zone=zone
        v=get(s,'vehicle','state','flight') or {}; i=v.get('instruments',{}); st=v.get('state',{})
        if get(s,'actor','state','crew_role')=='ACTOR_CREW_ROLE_PILOT' and i.get('altitude') is not None and 0<i.get('radar_altitude',0)<100 and i.get('vertical_speed_indicator',0)<-10 and not st.get('is_landed'):
            candidates.append(('descent','Caution, rapid descent near terrain. Check landing configuration.'))
        for pod in get(s,'weapons','countermeasures') or []:
            if pod.get('amount',0)<=2 and pod.get('type') in ('COUNTERMEASURE_TYPE_DECOY','COUNTERMEASURE_TYPE_NOISE'): candidates.append((pod['type'],'Low '+pod['type'].split('_')[-1].lower()+' countermeasure inventory.'))
        if ready:
            for key,line in candidates:
                if key=="descent" and now<self.altitude_next:continue
                if now-self.last.get(key,-1e9)>=90:
                    self.last[key]=now
                    if key=="descent":self.altitude_next=now+1080
                    return line
        return None

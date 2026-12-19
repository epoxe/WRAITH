"""Explicit allowlisted local game actions; no AI-generated RPCs."""
import time, re, threading
from command_text import command_phrase,blocked
from core import normalize
SERVICE='sc.game.telemetry.v1.GameTelemetryService'
BASE={'toggle landing gear':'v_toggle_landing_system','toggle lights':'v_lights','flight ready':'v_flightready','open mobi glass':'mobiglas','open star map':'v_starmap','request landing':'v_atc_request','switch master mode':'v_master_mode_cycle'}
EXTRA={'lights on':'v_lights_on','lights off':'v_lights_off','vtol on':'v_vtol_on','vtol off':'v_vtol_off','toggle vtol':'v_vtol_toggle','radar ping':'v_invoke_ping','hail target':'v_target_hail','wipe visor':'visor_wipe','shields on':'v_power_set_shields_on','weapons on':'v_power_set_weapons_on','engines on':'v_power_set_thrusters_on','power on':'v_power_set_on'}
GEAR={'extend landing gear','lower landing gear','deploy landing gear','deploy gear','extend gear','lower gear','landing gear down','gear down'}
UP={'retract landing gear','raise landing gear','retract gear','raise gear','landing gear up','gear up'}
NAV={'nav mode','navigation mode','switch to nav','switch to nav mode','enter nav mode','engage nav mode','set nav mode'}
SCM={'scm mode','switch to scm','switch to scm mode','enter scm mode','engage scm mode','set scm mode','combat mode'}
SEQUENCES={'prepare for landing':('v_master_mode_set_scm','v_deploy_landing_system','v_atc_request'),'prepare for takeoff':('v_flightready','v_atc_request'),'prepare for combat':('v_master_mode_set_scm','v_power_set_shields_on','v_power_set_weapons_on')}
EXPECTED={'v_deploy_landing_system':(('flight','state','gear'),'VEHICLE_COMPONENT_DEPLOYMENT_STATE_DEPLOYED'),'v_retract_landing_system':(('flight','state','gear'),'VEHICLE_COMPONENT_DEPLOYMENT_STATE_RETRACTED'),'v_master_mode_set_nav':(('master_mode','mode'),'VEHICLE_MASTER_MODE_NAVIGATION'),'v_master_mode_set_scm':(('master_mode','mode'),'VEHICLE_MASTER_MODE_SCM'),'v_lights_on':(('lights_enabled',),True),'v_lights_off':(('lights_enabled',),False),'v_vtol_on':(('flight','state','vtol'),'VEHICLE_COMPONENT_DEPLOYMENT_STATE_DEPLOYED'),'v_vtol_off':(('flight','state','vtol'),'VEHICLE_COMPONENT_DEPLOYMENT_STATE_RETRACTED'),'v_power_set_shields_on':(('power','shield_generators'),True),'v_power_set_weapons_on':(('power','weapons'),True),'v_power_set_thrusters_on':(('power','engines'),True),'v_power_set_on':(('power','powerplants'),True),'v_flightready':(('power','engines'),True)}
def read(snap,path):
    node=snap.get('vehicle',{}).get('state',{})
    for p in path:
        if not isinstance(node,dict):return None
        node=node.get(p)
    return node

def action_for(binding,phrase):
    p=command_phrase(phrase)
    if binding=='toggle landing gear':
        if p in GEAR or re.fullmatch(r'(?:put|bring|drop) (?:landing )?gear(?: down)?',p):return 'v_deploy_landing_system'
        if p in UP or re.fullmatch(r'(?:put|bring|drop) (?:landing )?gear up',p):return 'v_retract_landing_system'
    if binding=='switch master mode':
        if p in NAV or re.fullmatch(r'(?:go|change|switch) (?:over )?to nav(?: mode)?',p):return 'v_master_mode_set_nav'
        if p in SCM or re.fullmatch(r'(?:go|change|switch) (?:over )?to scm(?: mode)?',p):return 'v_master_mode_set_scm'
    return BASE.get(binding) or EXTRA.get(p)

class ActionLink:
    def __init__(self):self.names=frozenset();self.holdable=frozenset();self.rpc=None;self.status='API not connected';self.generation=0;self.error_code=None
    def clear(self):self.names=frozenset();self.holdable=frozenset();self.rpc=None;self.status='API disconnected';self.generation+=1;self.error_code=None
    def discover(self,ch,service,metadata=()):
        from google.protobuf.message_factory import GetMessageClass
        self.clear()
        try:
            def rpc(name):
                m=service.methods_by_name[name]
                if m.client_streaming or m.server_streaming:raise ValueError('Unexpected RPC shape')
                req=GetMessageClass(m.input_type);resp=GetMessageClass(m.output_type)
                return req,ch.unary_unary('/'+service.full_name+'/'+name,request_serializer=lambda x:x.SerializeToString(),response_deserializer=resp.FromString)
            req,call=rpc('ListTriggerableActions'); trigger,send=rpc('TriggerGameAction')
            listing=call(req(),timeout=1.5,metadata=metadata)
            self.names=frozenset(a.action_name for a in listing.actions)
            self.holdable=frozenset(a.action_name for a in listing.actions if getattr(a,"holdable",False))
            self.rpc=(trigger,send,metadata);self.status=f'API ready: {len(self.names)} actions' if self.names else 'API ready: no actions'
        except Exception as exc:
            self.error_code=exc.code() if callable(getattr(exc,'code',None)) else None
            self.status='API discovery unavailable'
    def send(self,name,hold_ms=0):
        rpc=self.rpc
        if rpc is None or name not in self.names:return 'unavailable'
        try:
            if type(hold_ms) is not int or not 0<=hold_ms<=10000:return 'rejected: invalid hold duration'
            req,call,metadata=rpc
            args={'action_name':name}
            if hold_ms:
                if name not in self.holdable or 'hold_ms' not in req.DESCRIPTOR.fields_by_name:return 'rejected: hold not allowed'
                args['hold_ms']=hold_ms
            result=call(req(**args),timeout=1.5+hold_ms/1000,metadata=metadata)
            enum=result.DESCRIPTOR.fields_by_name['status'].enum_type.values_by_number.get(result.status)
            status=enum.name if enum else 'UNKNOWN_STATUS'
            if status=='TRIGGER_GAME_ACTION_STATUS_OK':return 'accepted'
            if status=='TRIGGER_GAME_ACTION_STATUS_UNKNOWN_ACTION':return 'unavailable'
            return 'rejected: '+status
        except Exception as exc:
            # A timeout or lost response may follow successful execution. Never repeat.
            return 'uncertain: '+type(exc).__name__

def state_matches(actual,expected):
    if type(expected) is bool:return type(actual) is bool and actual==expected
    if expected=='VEHICLE_MASTER_MODE_NAVIGATION':
        return actual in ('VEHICLE_MASTER_MODE_NAVIGATION','VEHICLE_MASTER_MODE_NAV',1) and type(actual) is not bool
    numeric={'VEHICLE_MASTER_MODE_SCM':2,'VEHICLE_COMPONENT_DEPLOYMENT_STATE_DEPLOYED':3,'VEHICLE_COMPONENT_DEPLOYMENT_STATE_RETRACTED':1}
    return actual==expected or (type(actual) is int and expected in numeric and actual==numeric[expected])

def expected_for(name,before):
    if name in EXPECTED:return EXPECTED[name]
    if name=='v_lights':
        path=('lights_enabled',);v=read(before,path)
        if type(v) is bool:return path,not v
    elif name in ('v_toggle_landing_system','v_vtol_toggle'):
        path=('flight','state','gear' if name=='v_toggle_landing_system' else 'vtol')
        v=read(before,path)
        for old,new in (('VEHICLE_COMPONENT_DEPLOYMENT_STATE_DEPLOYED','VEHICLE_COMPONENT_DEPLOYMENT_STATE_RETRACTED'),('VEHICLE_COMPONENT_DEPLOYMENT_STATE_RETRACTED','VEHICLE_COMPONENT_DEPLOYMENT_STATE_DEPLOYED')):
            if state_matches(v,old):return path,new
    return None

def identity(snap):
    state=snap.get('vehicle',{}).get('state',{})
    if not (state.get('name') or state.get('class_name')):return None
    actor=snap.get('actor',{}).get('state',{})
    return state.get('name'),state.get('class_name'),actor.get('seat_name'),actor.get('crew_role')

def friendly(name,path,value):
    if path==('flight','state','gear'):return 'Landing gear '+('deployed' if value.endswith('DEPLOYED') else 'retracted')
    if path==('flight','state','vtol'):return 'VTOL '+('deployed' if value.endswith('DEPLOYED') else 'retracted')
    if path==('master_mode','mode'):return 'NAV mode active' if value=='VEHICLE_MASTER_MODE_NAVIGATION' else 'SCM mode active'
    if path==('lights_enabled',):return 'Lights '+('on' if value else 'off')
    if path[0]=='power':return path[1].replace('_',' ').capitalize()+' online'
    return name.replace('_',' ')+' confirmed'

class ActionVerifier:
    """Read-only, asynchronous observation. No retries, input, or spoken errors."""
    def __init__(self):
        self.lock=threading.Lock();self.pending={}
    def clear(self):
        with self.lock:self.pending.clear()
    def register(self,name,expected,before,generation,now=None):
        if not expected or identity(before) is None:return
        path,value=expected
        with self.lock:
            self.pending[path]=(name,value,identity(before),generation,before.get('header',{}).get('sequence'),before.get('vehicle'),(time.monotonic() if now is None else now)+12)
    def has_pending(self,expected):
        with self.lock:return bool(expected and expected[0] in self.pending)
    def cancel(self,expected):
        if expected:
            with self.lock:self.pending.pop(expected[0],None)
    def poll(self,snapshot,generation,connected=True,now=None):
        now=time.monotonic() if now is None else now
        confirmed=[]
        with self.lock:
            for path,(name,value,ship,gen,seq,old_vehicle,deadline) in list(self.pending.items()):
                if not connected or gen!=generation or now>=deadline:
                    del self.pending[path];continue
                current=identity(snapshot)
                if current is None:continue
                if current!=ship:
                    del self.pending[path];continue
                if snapshot.get('vehicle') is old_vehicle:continue
                if seq is not None and snapshot.get('header',{}).get('sequence')==seq:continue
                if state_matches(read(snapshot,path),value):
                    confirmed.append(friendly(name,path,value));del self.pending[path]
        return confirmed

def route(binding,phrase,bindings,armed,focused,driver_factory,telemetry,enabled=True,stop=lambda:False,verifier=None):
    if blocked(phrase):return False,'Ambiguous or conditional command. Please give one direct instruction.'
    if not armed:return False,'Controls are disarmed.'
    if not focused():return False,'Star Citizen must be the foreground application.'
    if hasattr(telemetry,'authenticated') and not telemetry.authenticated:return False,'Active 5.0 telemetry connection required.'
    if hasattr(telemetry,'authenticated') and not telemetry.snapshot():return False,'Fresh game telemetry required.'
    p=command_phrase(phrase);link=getattr(telemetry,'actions',None);snap=getattr(telemetry,'snapshot',lambda:{})
    if p in SEQUENCES and not binding:return False,'Issue each game action separately. Multi-action sequences are disabled.'
    action=action_for(binding,p)
    if not action:return False,'No supported 5.0 direct action.'
    if not enabled or link is None or action not in link.names:return False,'5.0 direct action unavailable. No keyboard fallback sent.'
    generation=link.generation
    if stop() or not focused() or generation!=link.generation:return False,'Command stopped.'
    before=snap();expected=expected_for(action,before)
    if action in EXPECTED and expected and state_matches(read(before,expected[0]),expected[1]) and not (verifier and verifier.has_pending(expected)):
        if verifier:verifier.cancel(expected)
        return True,'Already in requested state.'
    result=link.send(action)
    if result!='accepted':return False,'API '+result+'. No retry.'
    if verifier and expected:verifier.register(action,expected,before,generation)
    # An API OK is a successful acknowledgement, not a failed state check.
    # The verifier logs later telemetry confirmations, when observable.
    return True,'Command accepted.'

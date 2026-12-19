import json, re, time, threading, sys, os, subprocess
from collections import deque
from pathlib import Path

DEFAULT = {'roast_banter':True, 'existential_drift':True, 'wake_words':['wraith','computer','wrath'], 'voice_mode':'Both', 'mic_device':None, 'ptt_vk':164, 'plan_model':'auto', 'voice_engine':'kokoro', 'tts_profile':'Gaming', 'tts_device':'CPU', 'kokoro_voice':'bm_george', 'voice_engine_migrated':True, 'voice_bass':0.15, 'voice_volume':1.0, 'voice_depth':'Deep', 'robot_voice':'Tactical', 'voice_layer':True, 'voice_radio':True, 'voice_combat':True, 'voice_stutter':True, 'voice_alert_cue':True, 'voice_glitches':True, 'ambient_chirps':True, 'event_sounds':True, 'command_chirps':True, 'neural_length_scale':0.90, 'normal_voice_speed_migrated':True, 'voice_index':0, 'rate':175, 'direct_actions':True, 'controls_enabled':True, 'controls_default_on_migrated':True, 'control_editor_version':1, 'control_aliases':{}, 'vision_enabled':False, 'web_search':False, 'bindings':{'toggle landing gear':'n','toggle lights':'l','flight ready':'r','open mobi glass':'f1','open star map':'f2','request landing':'altleft+n','switch master mode':'b@0.65'}, 'telemetry_descriptor':'sc_official_5_0.desc', 'telemetry_auth_header':'authorization', 'telemetry_auth_bearer':True}

def load_config(path):
    if not path.exists(): path.write_text(json.dumps(DEFAULT,indent=2),encoding='utf-8')
    saved=json.loads(path.read_text(encoding='utf-8'))
    # One-time upgrade from old default-off releases. Preserve all other
    # preferences; a later explicit controls_enabled=false remains respected.
    if not saved.get('controls_default_on_migrated',False):
        saved['controls_enabled']=True
        saved['controls_default_on_migrated']=True
        tmp=path.with_suffix('.tmp')
        tmp.write_text(json.dumps(saved,indent=2),encoding='utf-8')
        tmp.replace(path)
    if not saved.get('normal_voice_speed_migrated',False):
        if saved.get('neural_length_scale',1.12)==1.12:
            saved['neural_length_scale']=0.90
        saved['normal_voice_speed_migrated']=True
        tmp=path.with_suffix('.tmp')
        tmp.write_text(json.dumps(saved,indent=2),encoding='utf-8')
        tmp.replace(path)
    if not saved.get('voice_engine_migrated',False):
        if saved.get('voice_engine','neural')=='neural':saved['voice_engine']='kokoro'
        saved['voice_engine_migrated']=True
        tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(saved,indent=2),encoding='utf-8');tmp.replace(path)
    # Repair invalid performance selections from the old dropdown.
    if saved.get('tts_profile',DEFAULT['tts_profile']) not in ('Gaming','Balanced','Maximum quality'):
        saved['tts_profile']=DEFAULT['tts_profile']
        tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(saved,indent=2),encoding='utf-8');tmp.replace(path)
    config=DEFAULT | saved
    config.pop('auto_enable_live_telemetry',None)
    if config['telemetry_descriptor'] in ('sc_extrait.desc','sc_5.desc'):config['telemetry_descriptor']='sc_official_5_0.desc'
    # Add the new command to old settings without resetting custom bindings.
    config['bindings']=dict(config['bindings'])
    if not saved.get('control_editor_version'):
        config['bindings'].setdefault('switch master mode',DEFAULT['bindings']['switch master mode'])
    config['control_aliases']=dict(config.get('control_aliases',{}))
    return config

def normalize(s): return ' '.join(re.findall(r"[a-z0-9]+",s.lower()))

def wake_split(text, words):
    text=normalize(text)
    for word in words:
        word=normalize(word)
        if text==word: return ''
        if text.startswith(word+' '): return text[len(word)+1:]
    return None

def read_memory(path):
    try: return json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError: return []

def save_memory(path, entries):
    tmp=path.with_suffix('.tmp'); tmp.write_text(json.dumps(entries[-100:],indent=2),encoding='utf-8'); tmp.replace(path)

class Telemetry:
    connection_generation=0
    def __init__(self, descriptor, config=None):
        from hybrid import ActionLink
        self.actions=ActionLink()
        self.config=config if config is not None else {}
        self.authenticated=False; self.auth_mode='Not connected'; self.stream_result='Not attempted'; self.action_result='Not attempted'; self.reconnect=threading.Event(); self.channel=None
        self.seen_state=False;self.missing_fields=[]
        self.events=deque(maxlen=256);self.sequence=None; self.descriptor=Path(getattr(sys,'_MEIPASS',Path(__file__).parent))/'sc_official_5_0.desc' if (Path(getattr(sys,'_MEIPASS',Path(__file__).parent))/'sc_official_5_0.desc').exists() else descriptor; self.lock=threading.Lock(); self.sections={}; self.status='Not started'; self.stop=threading.Event()
    def start(self): threading.Thread(target=self.run,daemon=True).start()
    def refresh_auth(self):
        self.reconnect.set(); self.authenticated=False; self.auth_mode='Not connected'; self.actions.clear()
        with self.lock:self.sections.clear();self.events.clear();self.sequence=None
        channel=self.channel
        if channel is not None:
            try:channel.close()
            except Exception:pass
    def diagnostic(self):
        return ('Star Citizen 5.0 telemetry | endpoint 127.0.0.1:2942 | '
                'stream: '+self.stream_result+' | actions: '+self.action_result+
                ' | status: '+self.status+' | auth format: authorization / Bearer')
    def schema(self):
        from google.protobuf import descriptor_pb2,descriptor_pool,message_factory
        if not self.descriptor.exists():
            raise ValueError('Install the official 5.0 descriptor using Install_SDK.bat.')
        new=False
        data=self.descriptor.read_bytes()
        if len(data)>8_388_608:raise ValueError('Schema too large')
        ds=descriptor_pb2.FileDescriptorSet.FromString(data)
        pool=descriptor_pool.DescriptorPool()
        pending=list(ds.file)
        while pending:
            remaining=[]
            for f in pending:
                try:pool.Add(f)
                except Exception:remaining.append(f)
            if len(remaining)==len(pending):raise ValueError('Incompatible descriptor dependencies')
            pending=remaining
        service=pool.FindServiceByName('sc.game.telemetry.v1.GameTelemetryService')
        if not {'ListTriggerableActions','TriggerGameAction'}.issubset(service.methods_by_name):raise ValueError('5.0 action schema required')
        self.action_service=service
        method=service.FindMethodByName('TelemetryStream')
        if not method.server_streaming or method.client_streaming:raise ValueError('Unexpected stream type')
        req=message_factory.GetMessageClass(method.input_type)
        resp=message_factory.GetMessageClass(method.output_type)
        self.missing_fields=[]
        for key in ('vehicle.state.health','vehicle.state.shields.level','vehicle.state.flight.instruments.g_meter.current'):
            desc=method.output_type
            for part in key.split('.'):
                field=desc.fields_by_name.get(part) if desc else None
                if field is None:
                    self.missing_fields.append(key)
                    break
                desc=field.message_type
        if new:
            tmp=self.descriptor.with_suffix('.download')
            tmp.write_bytes(data);tmp.replace(self.descriptor)
        return '/'+service.full_name+'/'+method.name,req,resp
    def run(self):
        try:
            import grpc
            from google.protobuf import json_format
        except ImportError:
            self.status='Missing gRPC dependencies. Run Install.bat.';return
        try:path,req,resp=self.schema()
        except Exception as exc:
            self.status='Schema error. See README. '+str(exc)[:100];return
        from telemetry_auth import load_secret,metadata
        denied=(grpc.StatusCode.UNAUTHENTICATED,grpc.StatusCode.PERMISSION_DENIED)
        rejected=None; reject_status=''
        while not self.stop.is_set():
            if self.reconnect.is_set():rejected=None; self.stream_result='Not attempted'; self.action_result='Not attempted'
            self.reconnect.clear()
            try:
                try:secret=load_secret()
                except Exception:
                    self.status='5.0 | Enter passphrase in Settings (credential store unavailable)'; self.stop.wait(2); continue
                if not secret or secret==rejected:
                    self.status=reject_status if secret and secret==rejected else '5.0 | Enter game passphrase in Settings'
                    self.stop.wait(2); continue
                try:auth=metadata(secret)
                except ValueError:
                    self.status='5.0 | Invalid game passphrase'; self.stop.wait(2); continue
                with grpc.insecure_channel('127.0.0.1:2942',options=(('grpc.enable_http_proxy',0),)) as ch:
                    self.channel=ch
                    self.status='5.0 | Waiting for game on port 2942'
                    grpc.channel_ready_future(ch).result(timeout=4)
                    stream=ch.unary_stream(path,request_serializer=lambda x:x.SerializeToString(),response_deserializer=resp.FromString)
                    self.connection_generation+=1
                    # Telemetry authentication is independent of action discovery.
                    # Do not give action RPC failures authority over the data stream.
                    self.actions.clear()
                    self.action_result='Waiting for verified stream'
                    self.stream_result='Awaiting first frame'
                    if self.reconnect.is_set():continue
                    self.status='5.0 | Checking telemetry stream'
                    call=stream(req(),metadata=auth)
                    last_frame=[time.monotonic()]
                    discovered=False
                    finished=threading.Event()
                    def watchdog(call=call,finished=finished,last_frame=last_frame):
                        while not finished.wait(.25):
                            if self.stop.is_set() or self.reconnect.is_set() or time.monotonic()-last_frame[0]>=5:
                                call.cancel();return
                    threading.Thread(target=watchdog,daemon=True).start()
                    try:
                        for msg in call:
                            last_frame[0]=time.monotonic()
                            if self.reconnect.is_set():break
                            frame=json_format.MessageToDict(msg,preserving_proto_field_name=True,always_print_fields_with_no_presence=True)
                            # Non-optional proto3 scalar zeros are omitted on the wire.
                            # Recover them only inside an explicitly supplied parent.
                            for section,fields in [('vehicle',('state','shields','level')),('actor',('vitals','health','current')),('actor',('vitals','oxygen','current')),('actor',('environment','breathable_atmosphere')),('vehicle',('state','power','powerplants')),('vehicle',('state','power','engines')),('vehicle',('state','power','weapons')),('vehicle',('state','power','shield_generators')),('vehicle',('state','lights_enabled')),('actor',('vitals','hunger','current')),('actor',('vitals','thirst','current')),('actor',('state','uec_balance')),('actor',('state','crime_stat')),('actor',('state','location','armistice_zone')),('vehicle',('state','flight','state','is_landed')),('vehicle',('state','flight','instruments','speed')),('vehicle',('state','flight','instruments','hydrogen_fuel')),('vehicle',('state','flight','instruments','boost','reserves')),('actor',('vitals','intoxication_level')),('vehicle',('state','flight','instruments','g_meter','current'))]:
                                node=frame.get(section);obj=getattr(msg,section,None)
                                for name in fields[:-1]:
                                    if not isinstance(node,dict) or name not in node:node=None;break
                                    node=node[name];obj=getattr(obj,name,None)
                                if isinstance(node,dict) and obj is not None:
                                    field=obj.DESCRIPTOR.fields_by_name.get(fields[-1])
                                    if field is not None and not field.has_presence:
                                        node.setdefault(field.name,getattr(obj,field.name))
                            self.accept(frame)
                            self.authenticated=True
                            if not discovered:self.auth_mode='Stream verified'
                            self.stream_result='OK (frame received)'
                            self.status='5.0 | '+self.auth_mode
                            if not discovered and not self.reconnect.is_set():
                                discovered=True
                                self.actions.discover(ch,self.action_service,auth)
                                code=self.actions.error_code
                                self.action_result=('Unavailable: '+getattr(code,'name','unknown')) if code else self.actions.status
                                if self.reconnect.is_set():self.actions.clear()
                                elif code:
                                    self.auth_mode='Stream verified / actions unavailable'
                                elif not self.actions.names:
                                    self.auth_mode='Stream verified / no actions'
                                else:self.auth_mode='Stream verified / actions ready'
                                self.status='5.0 | '+self.auth_mode
                            if self.stop.is_set():break
                    finally:
                        finished.set()
                        call.cancel()
            except grpc.FutureTimeoutError:
                self.stream_result='Port not ready'
                self.status='Waiting for Star Citizen on port 2942'
            except Exception as exc:
                code=exc.code() if isinstance(exc,grpc.RpcError) else None
                name=getattr(code,'name','UNKNOWN')
                if self.reconnect.is_set() or self.stop.is_set():
                    self.stream_result='Reconnect requested'
                elif code in denied:
                    rejected=secret
                    self.stream_result=name
                    reject_status=('5.0 | Stream UNAUTHENTICATED; check game passphrase' if code==grpc.StatusCode.UNAUTHENTICATED
                                   else '5.0 | Stream PERMISSION_DENIED; check service access')
                    self.status=reject_status
                elif name=='RESOURCE_EXHAUSTED':
                    self.stream_result=name
                    self.status='5.0 | Game rate limited authentication; waiting'
                elif name=='UNAVAILABLE':
                    self.stream_result=name
                    self.status='5.0 | Telemetry unavailable; check game settings'
                else:
                    self.stream_result=name
                    self.status='5.0 | Stream disconnected: '+name
            self.authenticated=False; self.auth_mode='Not connected'; self.channel=None
            self.actions.clear()
            with self.lock:self.sections.clear();self.events.clear();self.sequence=None;self.seen_state=False
            self.stop.wait(2)
    def accept(self,frame):
        now=time.monotonic()
        with self.lock:
            seq=frame.get('header',{}).get('sequence')
            if seq is not None and seq==self.sequence:return
            self.sequence=seq
            for key in ('weapons','turret'):
                if key in frame:self.sections[key]=(now,frame[key])
                else:self.sections.pop(key,None)
            for key in ('header','game'):
                if key in frame:self.sections[key]=(now,frame[key])
            self.events.extend(frame.get('events',{}).get('events',[]))
            if 'actor' not in frame:self.sections.pop('actor',None)
            if 'vehicle' not in frame:self.sections.pop('vehicle',None)
            if 'actor' in frame:
                actor=frame['actor']; prior=self.sections.get('actor',(0,{}))
                state=actor.get('state',{}); contract=state.get('tracked_contract')
                old=prior[1].get('state',{}).get('tracked_contract',{})
                if isinstance(contract,dict) and contract.get('revision',0)==old.get('revision',0) and 'details' not in contract and 'details' in old:
                    contract['details']=old['details']
                self.sections['actor']=(now,actor)
            if 'vehicle' in frame:
                vehicle=frame['vehicle']
                if 'state' in vehicle:
                    if vehicle['state']:self.seen_state=True
                elif vehicle and 'vehicle' in self.sections:
                    # A non-state update must not replace or refresh the last ship state.
                    return
                self.sections['vehicle']=(now,vehicle)
    def drain_events(self):
        with self.lock:
            result=list(self.events);self.events.clear();return result
    def snapshot(self):
        with self.lock: return {k:v for k,(t,v) in self.sections.items() if time.monotonic()-t<3}

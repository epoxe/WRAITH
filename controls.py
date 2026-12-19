"""Explicit local command aliases; no model-controlled input or automation."""
import re
import time
import math
from core import normalize

ALIASES={
    'request landing':('request takeoff','requests takeoff','request take off','requests take off','request landing clearance','request takeoff clearance','request take off clearance','request atc','contact atc','call atc','request landing','requests landing'),
    'toggle landing gear':('landing gear','toggle landing gear','toggle gear','extend landing gear','retract landing gear','lower landing gear','raise landing gear','deploy landing gear','deploy gear','extend gear','lower gear','raise gear','retract gear','landing gear down','landing gear up','gear up','gear down'),
    'switch master mode':('switch master mode','toggle master mode','cycle master mode','nav mode','navigation mode','scm mode','switch to nav','switch to scm','switch to nav mode','switch to scm mode','enter nav mode','enter scm mode','engage nav mode','engage scm mode','set nav mode','set scm mode','combat mode'),
    'toggle lights':('toggle lights','toggle ship lights','ship lights'),
    'flight ready':('flight ready','prepare for flight'),
    'open mobi glass':('open mobi glass','open mobiglas','open mobi glas','mobi glass'),
    'open star map':('open star map','open starmap','star map')
}
KEY_ALIASES={'leftalt':'altleft','rightalt':'altright','leftctrl':'ctrlleft','rightctrl':'ctrlright','leftshift':'shiftleft','rightshift':'shiftright'}
def command_aliases(name,overrides=None):
    return tuple((overrides or {}).get(name,ALIASES.get(name,())))

def resolve_control(text,bindings,overrides=None):
    cmd=normalize(text)
    for name in bindings:
        if cmd==normalize(name):return name
    for name in bindings:
        if any(cmd==normalize(alias) for alias in command_aliases(name,overrides)):return name
    return None

RESERVED={'status report','telemetry status','ship status','list ship controls','what controls do you know','show ship controls','list controls','cancel timers','clear timers','what do you remember','show memory','wraith','computer','wrath'}
def reserved_phrase(phrase):
    return phrase in RESERVED or phrase.startswith(('remember ','remember that ','look at ','scan screen ','analyze screen ','read screen ')) or bool(re.fullmatch(r'(?:start|set)(?: a)? \d+ (?:minute|minutes|second|seconds)(?: timer)?',phrase))

def edit_command(bindings,overrides,original,name,alias_text,binding,mapping):
    """Validate first; return new dictionaries, never mutate active profiles."""
    name=normalize(name)
    if not name:raise ValueError('Enter a spoken command.')
    aliases=list(dict.fromkeys(normalize(a) for a in re.split(r'[;\n]+',alias_text) if normalize(a)))
    aliases=[a for a in aliases if a!=name]
    for phrase in [name,*aliases]:
        if reserved_phrase(phrase):raise ValueError('Reserved W.R.A.I.T.H. phrase: '+phrase)
        for other in bindings:
            if other!=original and (phrase==normalize(other) or any(phrase==normalize(a) for a in command_aliases(other,overrides))):
                raise ValueError('Phrase already belongs to '+other+': '+phrase)
    keys,hold=parse_binding(binding)
    if len(set(keys))!=len(keys):raise ValueError('The same key cannot appear twice in a chord.')
    unsupported=[k for k in keys if k not in mapping or mapping[k] is None]
    if unsupported:raise ValueError('Unsupported key: '+', '.join(unsupported))
    new_bindings=dict(bindings);new_aliases=dict(overrides)
    if original is not None:
        if original not in new_bindings:raise ValueError('Command no longer exists.')
        new_bindings.pop(original);new_aliases.pop(original,None)
    new_bindings[name]='+'.join(keys)+(f'@{hold:g}' if hold else '')
    new_aliases[name]=aliases
    return new_bindings,new_aliases,name

def delete_command(bindings,overrides,name):
    new_bindings=dict(bindings);new_aliases=dict(overrides)
    new_bindings.pop(name,None);new_aliases.pop(name,None)
    return new_bindings,new_aliases

def binding_keys(binding):
    if not isinstance(binding,str):raise ValueError('Binding must be text.')
    keys=[x.strip().lower().replace(' ','') for x in binding.split('+')]
    if not keys or any(not k for k in keys):raise ValueError('Invalid key binding.')
    return [KEY_ALIASES.get(k,k) for k in keys]
def parse_binding(binding):
    """Single key/chord with optional bounded final-key hold: b@0.65."""
    if not isinstance(binding,str):raise ValueError('Binding must be text.')
    key_text,sep,duration=binding.partition('@')
    hold=0.
    if sep:
        hold=float(duration)
        if not math.isfinite(hold) or not .1<=hold<=2.0:
            raise ValueError('Hold duration must be 0.1 to 2 seconds.')
    return binding_keys(key_text),hold

def send_binding(driver,binding,focused,sleep=time.sleep,clock=time.monotonic):
    if not focused():return False,'Star Citizen is not the foreground application.'
    keys,hold=parse_binding(binding)
    mapping=getattr(driver,'KEYBOARD_MAPPING',{})
    if any(k not in mapping or mapping[k] is None for k in keys):return False,'Unsupported key in settings: '+', '.join(k for k in keys if k not in mapping or mapping[k] is None)
    held=[]
    ok=False;message='Input canceled.'
    try:
        for key in keys[:-1]:
            if not focused():return False,'Game focus changed; input canceled.'
            held.append(key)
            if driver.keyDown(key) is False:return False,'Windows rejected the modifier key.'
        if not focused():return False,'Game focus changed; input canceled.'
        if hold:
            held.append(keys[-1])
            if driver.keyDown(keys[-1]) is False:return False,'Windows rejected the held key.'
            deadline=clock()+hold
            while True:
                if not focused():return False,'Game focus changed; input canceled.'
                remaining=deadline-clock()
                if remaining<=0:break
                sleep(min(.05,remaining))
        elif driver.press(keys[-1]) is False:return False,'Windows rejected the keypress.'
        ok=True;message='Input sent. The game has not confirmed the result.'
    finally:
        failures=[]
        for key in reversed(held):
            try:
                if driver.keyUp(key) is False:failures.append(key)
            except Exception:failures.append(key)
        if failures:
            raise RuntimeError('Could not release '+', '.join(failures)+'. Check your keyboard.')
    return ok,message

def execute_control(binding,bindings,armed,focused,driver_factory):
    """Return explicit success/failure, never hand a control request to the AI."""
    if not armed:return False,'Controls are disarmed. Enable controls in settings and check Arm controls.'
    try:
        if not focused():return False,'Star Citizen must be the foreground application. Use voice while focused on the game.'
        return send_binding(driver_factory(),bindings[binding],focused)
    except Exception as exc:
        return False,'Could not send the key command: '+str(exc)

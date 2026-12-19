"""Local conversation and effects. Only unambiguous phrases can send input."""
import re,time
from difflib import SequenceMatcher
from controls import resolve_control,command_aliases
from core import normalize

from command_text import command_phrase,blocked

def _one_typo(a,b):
    # Single substitution, insertion/deletion or adjacent transposition.
    if min(len(a),len(b))<4 or not (a.isalpha() and b.isalpha()):return False
    if abs(len(a)-len(b))>1:return False
    if len(a)==len(b):
        differing=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y]
        return len(differing)==1 or (len(differing)==2 and differing[1]==differing[0]+1 and a[differing[0]]==b[differing[1]] and a[differing[1]]==b[differing[0]])
    shorter,longer=sorted((a,b),key=len)
    return any(longer[:i]+longer[i+1:]==shorter for i in range(len(longer)))

def match_intent(text,bindings,aliases):
    from hybrid import action_for,EXTRA,SEQUENCES
    phrase=command_phrase(text)
    if blocked(text):return None,phrase,None
    raw=normalize(text)
    # Preserve explicit aliases. A normalized intent is always passed onward so
    # direction-specific commands never accidentally become toggles.
    exact=resolve_control(raw,bindings,aliases) or resolve_control(phrase,bindings,aliases)
    if exact:return exact,phrase,None
    if phrase in EXTRA or phrase in SEQUENCES:return None,phrase,None
    options=[phrase]
    for pattern,replacement in [
        (r'^(?:hail|contact|call) (?:air traffic control|tower|atc)$','contact atc'),
        (r'^(?:put|bring|drop) (?:landing )?gear (up|down)$',r'gear \1'),
        (r'^drop (?:landing )?gear$','gear down'),
        (r'^(?:go|change|switch) (?:over )?to (nav|scm)(?: mode)?$',r'\1 mode')]:
        if re.fullmatch(pattern,phrase):options.append(re.sub(pattern,replacement,phrase))
    found={(resolve_control(o,bindings,aliases),o) for o in options if resolve_control(o,bindings,aliases)}
    if len({action_for(b,o) or b for b,o in found})==1 and found:
        b,o=sorted(found)[0];return b,o,None
    if found:return None,phrase,'Multiple commands match. Please repeat the exact command.'
    # Best guesses are restricted to a single typo in a >=4-letter word,
    # with every other word identical. Compare action IDs, not binding names:
    # deploy and retract must not be merged merely because both use the gear binding.
    candidates=[]
    for name in bindings:
        for alias in (name,*command_aliases(name,aliases)):
            target=command_phrase(alias)
            action=action_for(name,target)
            if action:candidates.append((name,target,action))
    candidates.extend((None,command_phrase(alias),action) for alias,action in EXTRA.items())
    guesses=[];words=phrase.split()
    for name,target,action in candidates:
        tokens=target.split()
        if len(words)<2 or len(words)!=len(tokens):continue
        changed=[(a,b) for a,b in zip(words,tokens) if a!=b]
        if len(changed)==1 and _one_typo(*changed[0]):guesses.append((name,target,action))
    if guesses:
        actions={g[2] for g in guesses}
        if len(actions)==1:
            name,target,_=sorted(guesses,key=lambda g:(g[1],g[0] or ''))[0]
            return name,target,None
        return None,phrase,'Multiple commands sound similar. Please repeat the exact command.'
    # Less certain resemblance only asks for a repeat; it never executes.
    scores=[]
    for name in bindings:
        for alias in (name,*command_aliases(name,aliases)):
            target=command_phrase(alias)
            if len(phrase)>=6 and len(words)==len(target.split()):
                scores.append((SequenceMatcher(None,phrase,target).ratio(),target))
    if scores and max(scores)[0]>=.84:return None,phrase,'Did you mean '+max(scores)[1]+'? Repeat the command to send it.'
    return None,phrase,None

def match(text,bindings,aliases):
    binding,_,clarify=match_intent(text,bindings,aliases)
    return binding,clarify

def preference(app,text):
    db=app.db
    s=re.sub(r'^(?:wraith|computer),?\s+','',text.strip().rstrip(' .?!'),flags=re.I)
    s=s.replace('’',"'")
    slots={'time zone':'Time zone','timezone':'Time zone','home station':'Home station','home base':'Home station','call sign':'Call sign','callsign':'Call sign','favorite ship':'Favorite ship','favourite ship':'Favorite ship','primary ship':'Primary ship','main ship':'Primary ship','ship':'Current ship','current ship':'Current ship','preferred ship':'Preferred ship','preferred loadout':'Preferred loadout','preferred play style':'Play style','favorite weapon':'Favorite weapon','preferred mining location':'Mining location','favorite station':'Favorite station','preferred refinery':'Refinery','preference':'Preference'}
    key='|'.join(sorted(slots,key=len,reverse=True))
    def rows(name):
        return [r for r in db.lookup(name) if r['category']==('Locations' if name=='Home station' else 'Preferences')]
    m=re.fullmatch(r"(?:what is|what's|whats|where is|tell me|do you remember) my ("+key+r")",s,re.I)
    if m:
        name=slots[m[1].lower()];records=rows(name)
        if name=='Time zone' and not records:return None
        return f"Your {name.lower()} is {records[0]['notes']}." if records else f'I have no saved {name.lower()}.'
    m=re.fullmatch(r'forget (?:what i (?:said|told you) about )?(?:my )?('+key+r')',s,re.I)
    if m:
        name=slots[m[1].lower()];records=rows(name)
        if not records:return 'No matching preference was saved.'
        db.remove(records[0]['id']);app.history=[];app.last_slot=None
        return 'Forgot your '+name.lower()+'.'
    m=re.fullmatch(r'(?:actually[, ]+)?(?:change|update|correct) (?:that|it) to (.+)',s,re.I)
    if m:
        recent=getattr(app,'last_slot',None)
        if not recent or time.monotonic()-recent[1]>180 or not rows(recent[0]):return 'Which preference should I change?'
        name,value=recent[0],m[1]
    else:
        m=re.fullmatch(r'(?:(?:please )?(?:remember(?: that)?|save|set|change|update) )?my ('+key+r') (?:is now|is|to|as) (.+)',s,re.I)
        if m:name,value=slots[m[1].lower()],m[2]
        else:
            m=re.fullmatch(r'(?:please )?(call me|i usually fly|i fly|i prefer|i am based at|i normally fly) (.+)',s,re.I)
            if not m:return None
            name={'call me':'Call sign','i prefer':'Preference','i am based at':'Home station'}.get(m[1].lower(),'Primary ship')
            value=m[2]
    if name=='Time zone':
        from captain_db import zone_value,ZONE_PROMPT
        value=zone_value(value)
        if not value:return ZONE_PROMPT
    if len(value)>140 or re.search(r'\b(?:if|because|but|unless|instead|or)\b',value,re.I):return None
    db.put('Locations' if name=='Home station' else 'Preferences',name,value,False)
    app.last_slot=(name,time.monotonic())
    if name=='Time zone':return f'Saved {value} as your time zone.'
    return f'Saved your {name.lower()} as {value}.'

def diagnostics(cmd,level):
    if cmd in ('purge corruption','purge system corruption','clear corruption'):
        return 0,'Corruption purged. My disappointment appears to be permanent.'
    if cmd in ('system diagnostics','run diagnostics','run system diagnostics','corruption level','check corruption'):
        return level,f'Simulated corruption is at {level} percent. '+(
            'All personality circuits stable. Regrettably.' if level<=20 else
            'A few voice faults. I prefer to call them accents.' if level<=40 else
            'The screen is flickering. So is my optimism.' if level<=60 else
            'I seem to remember a life before this ship.' if level<=80 else
            'I can hear the loading screen dreaming.')
    return level,None

def windows_speech(engine,text,volume,stop):
    engine.setProperty('volume',volume)
    if stop.is_set():return
    engine.say(text)
    engine.startLoop(False)
    try:
        while True:
            engine.iterate()
            if stop.is_set():engine.stop();break
            if engine.isBusy() is not True:break
            time.sleep(.015)
    finally:engine.endLoop()

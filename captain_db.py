"""Local game-only intelligence notebook. No automated targeting or actions."""
import sqlite3, json, re
from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing

CATEGORIES=('Hostiles','Friendlies','Contacts','Fleet','Locations','Intelligence','Preferences','Mission history','Notes')
CONTACTS=CATEGORIES[:3]
MAX_NOTE=4000

def stamp(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def name_key(name): return ' '.join(name.casefold().split())
def group(category): return 'contact' if category in CONTACTS else category
def clean_name(s): return str(s).strip().strip('"“”').rstrip(' .?!').strip()

class CaptainDB:
    def __init__(self,path,legacy=None):
        self.path=Path(path)
        with closing(self.connect()) as c, c:
            c.execute('CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY, category TEXT NOT NULL, identity_group TEXT NOT NULL, name_key TEXT NOT NULL, name TEXT NOT NULL, notes TEXT NOT NULL, created TEXT NOT NULL, updated TEXT NOT NULL, UNIQUE(identity_group,name_key))')
            c.execute('CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT)')
            if legacy is not None and not c.execute("SELECT 1 FROM metadata WHERE key='legacy_imported'").fetchone():
                if Path(legacy).exists():
                    data=json.loads(Path(legacy).read_text(encoding='utf-8'))
                    if not isinstance(data,list) or not all(isinstance(x,str) for x in data): raise ValueError('Invalid legacy memory; original file preserved.')
                    for item in data:
                        if item.strip(): self._put(c,'Notes',item[:160],item,append=False)
                c.execute("INSERT INTO metadata VALUES ('legacy_imported','yes')")
    def connect(self):
        c=sqlite3.connect(self.path,timeout=5)
        c.row_factory=sqlite3.Row
        return c
    def _put(self,c,category,name,notes='',append=True):
        if category not in CATEGORIES: raise ValueError('Unknown category')
        name=clean_name(name); notes=str(notes).strip()
        if not name or len(name)>160 or len(notes)>MAX_NOTE: raise ValueError('Use a name of 1–160 characters and notes up to 4000 characters.')
        key=name_key(name); g=group(category); now=stamp()
        existing=c.execute('SELECT * FROM records WHERE identity_group=? AND name_key=?',(g,key)).fetchone()
        if existing:
            if append:
                prior=existing['notes']
                notes=(prior+'\n'+notes).strip() if notes and notes!=prior and notes not in prior.splitlines() else prior
                if len(notes)>MAX_NOTE: raise ValueError('Note limit reached; edit the record in the database.')
            c.execute('UPDATE records SET category=?, name=?, notes=?,updated=? WHERE id=?',(category,name,notes,now,existing['id']))
            return existing['id']
        return c.execute('INSERT INTO records(category,identity_group,name_key,name,notes,created,updated) VALUES (?,?,?,?,?,?,?)',(category,g,key,name,notes,now,now)).lastrowid
    def put(self,category,name,notes='',append=True):
        with closing(self.connect()) as c,c: return self._put(c,category,name,notes,append)
    def edit(self,ident,category,name,notes):
        name=clean_name(name); notes=str(notes).strip()
        if category not in CATEGORIES or not name or len(name)>160 or len(notes)>MAX_NOTE: raise ValueError('Invalid name, category or note length.')
        with closing(self.connect()) as c,c:
            result=c.execute('UPDATE records SET category=?,identity_group=?,name_key=?,name=?,notes=?,updated=? WHERE id=?',(category,group(category),name_key(name),name,notes,stamp(),ident))
            if not result.rowcount: raise ValueError('Record no longer exists.')
    def remove(self,ident):
        with closing(self.connect()) as c,c: return bool(c.execute('DELETE FROM records WHERE id=?',(ident,)).rowcount)
    def rows(self,query='',category=None):
        query=query.casefold().strip()
        with closing(self.connect()) as c:
            records=[dict(r) for r in c.execute('SELECT * FROM records ORDER BY updated DESC,id DESC')]
        return [r for r in records if (not category or r['category']==category) and (not query or query in (r['name']+' '+r['notes']).casefold())]
    def lookup(self,name):
        key=name_key(clean_name(name))
        return [r for r in self.rows() if r['name_key']==key]
    def context(self,query,limit=25):
        q=name_key(query); rows=self.rows()
        def score(r):
            return bool(re.search(r'(?<!\w)'+re.escape(r['name_key'])+r'(?!\w)',q))
        rows.sort(key=lambda r:(r['category']=='Preferences' and r['name_key']=='time zone',score(r),r['category']=='Preferences'),reverse=True)
        return [{k:r[k] if k!='notes' else r[k][:500] for k in ('category','name','notes')} for r in rows[:limit]]
    def export_file(self,path):
        Path(path).write_text(json.dumps({'version':1,'records':self.rows()},indent=2,ensure_ascii=False),encoding='utf-8')
    def import_file(self,path):
        path=Path(path)
        if path.stat().st_size>5_000_000: raise ValueError('Import too large.')
        data=json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data,dict) or data.get('version')!=1 or not isinstance(data.get('records'),list): raise ValueError('Not a WRAITH database export.')
        with closing(self.connect()) as c,c:
            count=0
            for r in data['records']:
                if not isinstance(r,dict) or not all(isinstance(r.get(k),str) for k in ('category','name','notes')): raise ValueError('Invalid record in export.')
                if c.execute('SELECT 1 FROM records WHERE identity_group=? AND name_key=?',(group(r['category']),name_key(clean_name(r['name'])))).fetchone(): continue
                self._put(c,r['category'],r['name'],r['notes'],False);count+=1
        return count
    def clear(self):
        with closing(self.connect()) as c,c: c.execute('DELETE FROM records')

def record_summary(r):
    return f"{r['name']}, {r['category'].lower()}. {r['notes']}".strip()

ZONE_PROMPT='Which time zone should I save? For example, Central Time.'
ZONE_NAME=r'(?:central|eastern|pacific|mountain|alaska|hawaii|atlantic|british summer|greenwich mean|india standard|australian eastern)(?: standard| daylight)?(?: time)?(?: zone)?|[ecmp][sd]t|utc|gmt|[a-z_]+/[a-z_]+'
def zone_value(value):
    value=re.sub(r"^(?:i(?:'m| am) (?:in|on)|it(?:'s| is)|use|the) ","",value.strip(),flags=re.I)
    value=re.sub(r'[, ]+please$','',value,flags=re.I)
    if not re.fullmatch(ZONE_NAME,value,re.I):return None
    if '/' in value:return value
    if len(value)==3:return value.upper()
    value=re.sub(r' zone$','',value,flags=re.I).title()
    return value if value.endswith(' Time') else value+' Time'

def time_zone_request(s):
    s=s.lower().replace('’',"'").replace('timezone','time zone')
    s=re.sub(r'\b([ecmp]) s t\b',r'\1st',s)
    s=re.sub(r'[,.:!?]+',' ',s)
    s=' '.join(s.split())
    s=re.sub(r'^(?:wraith|computer) ','',s)
    s=re.sub(r'^(?:can you |could you |would you |i want you to |i need you to )?(?:please )?','',s)
    direct=bool(re.match(r'^(?:always )?(?:use|remember|save|store) ',s))
    s=re.sub(r'^(?:always |please )?(?:remember|save|store|set|update|change|use|keep in mind|make a note)(?: that| this)? ','',s)
    s=re.sub(r' (?:from now on|for future reference|in (?:your|my|the) database|please)$','',s)
    if direct and zone_value(s):return zone_value(s)
    m=re.fullmatch(r'(?:when i (?:ask|say|refer to) .{1,80}? (?:i mean|use)|my (?:default )?time zone (?:is|as|to) the) (.+)',s)
    if m:return zone_value(m[1])
    m=re.fullmatch(r"(?:my (?:default )?time zone(?: is| to| as)?|i(?:'m| am| m) (?:in|on)(?: the)?|i (?:mean|use)|all times (?:are )?in) (.+)",s)
    if m:return zone_value(m[1])
    m=re.fullmatch(r'(.+?) as my (?:default )?time zone',s)
    if m:return zone_value(m[1])
    return None

def zone_question(s):
    q=s.casefold().replace('timezone','time zone')
    return ('time zone' in q and re.match(r"^(?:what|which|how come|why|do you remember|did you|have you|can you tell me|do you know|tell me)\b",q)) or q in ('my time zone','show my time zone')

def save_zone(db,value):
    db.put('Preferences','Time zone',value,False)
    return f'Saved {value} as your time zone.'


# Explicit user commands only. Never parse model responses, telemetry, or screenshots as commands.
def handle_memory(db,text):
    s=text.strip().rstrip('.?!').strip()
    s=re.sub(r'^(?:wraith|computer),?\s+','',s,flags=re.I)
    s=' '.join(s.replace('’',"'").split())
    if zone_question(s):
        rows=[r for r in db.lookup('Time zone') if r['category']=='Preferences']
        if rows:return 'Your saved time zone is '+rows[0]['notes']+'.'
        return 'No time zone is saved yet. '+ZONE_PROMPT
    zone=time_zone_request(s)
    if zone:return save_zone(db,zone)
    s=re.sub(r'^(?:(?:can|could|would) you |i (?:want|need) you to )?(?:please,? )?(?:always )?(?=(?:remember|save|store|keep in mind|make a note|add)\b)','',s,flags=re.I)
    if re.match(r'^(?:remember|save|store|set|change|update)\b',s,re.I) and re.search(r'\b(?:my time ?zone|what time ?zone|which time ?zone)\b',s,re.I):
        return ZONE_PROMPT
    if re.match(r'^(?:why|how come|did you|do you|what|when|where|who|can you explain)\b',s,re.I) and re.search(r'\b(?:remember|saved?|database)\b',s,re.I) and not s.lower().startswith(('what do you remember','what do we remember')):
        return 'I can save facts locally. Say remember that, followed by the fact. Say show memory to check saved entries.'
    patterns=[
        ('Hostiles',r'(?:add|put|mark)\s+(?:player\s+)?(.+?)\s+(?:to|on|as)\s+(?:my\s+|the\s+)?(?:kill[- ]on[- ](?:sight|site)|kos|hostile(?: contacts)?)(?:\s+list)?'),
        ('Hostiles',r'(?:remember\s+that\s+)?(?:player\s+)?(.+?)\s+is\s+(?:hostile|kill[- ]on[- ](?:sight|site)|kos)'),
        ('Hostiles',r'(?:i want|put)\s+(?:player\s+)?(.+?)\s+on\s+(?:my|the)\s+(?:kill[- ]on[- ](?:sight|site)|kos)(?:\s+list)?'),
        ('Hostiles',r'(?:remember\s+that\s+)?(?:i want to|i will|we should)\s+kill\s+(?:player\s+)?(.+?)\s+on\s+(?:sight|site)'),
        ('Friendlies',r'(?:add|put|mark)\s+(?:player\s+)?(.+?)\s+(?:to|on|as)\s+(?:my\s+|the\s+)?(?:friendly(?: contacts)?|friendlies)(?:\s+list)?'),
        ('Friendlies',r'(?:remember\s+that\s+)?(?:player\s+)?(.+?)\s+is\s+(?:friendly|an ally|a friendly)'),
        ('Contacts',r'(?:mark|classify)\s+(?:player\s+)?(.+?)\s+as\s+neutral'),
    ]
    # A second sentence (or explicit because/reason phrase) is stored as the encounter note.
    m=re.match(r'^(.*?)(?:\.\s+|;\s*|,?\s+because\s+)(.+)$',s,flags=re.I)
    command,notes=(m[1],m[2]) if m else (s.rstrip('.'),'')
    for cat,pattern in patterns:
        matched=re.fullmatch(pattern,command,re.I)
        if matched:
            name=clean_name(matched[1]); db.put(cat,name,notes)
            return f'{name} recorded as an in-game {"hostile" if cat=="Hostiles" else "friendly"} contact.' if cat!='Contacts' else f'{name} marked neutral in the game contact database.'
    m=re.fullmatch(r'(?:remove|take)\s+(?:player\s+)?(.+?)\s+(?:from|off)\s+(?:my\s+|the\s+)?(?:kill[- ]on[- ](?:sight|site)|kos|hostile)(?:\s+list)?',command,re.I)
    if m:
        matches=[r for r in db.lookup(m[1]) if r['category']=='Hostiles']
        if not matches:return f'{clean_name(m[1])} is not on your hostile list.'
        db.put('Contacts',matches[0]['name'])
        return f'{matches[0]["name"]} removed from the hostile list. Previous notes retained.'
    m=re.fullmatch(r'(?:remember|add|save|log)\s+(?:my\s+)?(ship|fleet|location|intel|intelligence|preference|mission|note|contact)\s+(.+?)(?:\s*:\s*|\s+with\s+)(.+)',s,re.I)
    if m:
        cat={'ship':'Fleet','fleet':'Fleet','location':'Locations','intel':'Intelligence','intelligence':'Intelligence','preference':'Preferences','mission':'Mission history','note':'Notes','contact':'Contacts'}[m[1].lower()]
        db.put(cat,m[2],m[3]);return f'{cat} updated. {clean_name(m[2])} is saved.'
    m=re.fullmatch(r'(?:remember\s+that\s+)?(?:my\s+)?home station is\s+(.+)',s,re.I)
    if m:
        db.put('Locations','Home station',m[1],False);return f'Home station saved as {clean_name(m[1])}.'
    m=re.fullmatch(r'(?:remember|save|store|keep in mind|make a note of|make a note)(?: that| this)?[,: ]+(.+)',s,re.I)
    if m:
        if m[1].lower() in ('that','this','it','what i said','that for me'):
            return 'Please say remember that, followed by the fact to save.'
        db.put('Notes',m[1][:160],m[1],False);return 'Saved in your Captain’s Database.'
    m=re.fullmatch(r'(?:do we know anything about|what do (?:you|we) know about|what do you remember about|look up contact|check contact|is there anything on)\s+(.+)',s,re.I)
    if m:
        found=db.lookup(m[1]) or db.rows(m[1])
        return ' '.join(record_summary(r) for r in found[:10]) or f'No saved intelligence for {clean_name(m[1])}.'
    m=re.fullmatch(r'(?:is|check if)\s+(.+?)\s+(?:on (?:my|the) (?:kill[- ]on[- ](?:sight|site)|kos) list|hostile)',s,re.I)
    if m:
        found=[r for r in db.lookup(m[1]) if r['category'] in CONTACTS]
        return record_summary(found[0]) if found else f'{clean_name(m[1])} is not in the contact database.'
    if re.fullmatch(r'(?:show|list|read|who is on|what is on|what.s on|who.s on)\s+(?:my\s+|the\s+)?(?:kill[- ]on[- ](?:sight|site)|kos|hostile(?: contacts)?)(?:\s+list)?',s,re.I):
        records=db.rows(category='Hostiles')
        return f'{len(records)} hostile game contacts. '+', '.join(r['name'] for r in records[:20])+('. More in the database.' if len(records)>20 else '.') if records else 'No hostile contacts recorded.'
    m=re.fullmatch(r'(?:show|list|read)\s+(?:my\s+|the\s+)?(fleet|locations|friendlies|friendly contacts|preferences|mission history|intelligence|notes|contacts)',s,re.I)
    if m:
        category={k.casefold():k for k in CATEGORIES}.get(m[1].casefold(),'Friendlies')
        records=db.rows(category=category)
        return (f'{len(records)} {category.lower()} records. '+', '.join(r['name'] for r in records[:15])+'.') if records else f'No {category.lower()} saved.'
    m=re.fullmatch(r'who is\s+(.+)',s,re.I)
    if m:
        matches=db.lookup(m[1])
        if matches:return ' '.join(record_summary(r) for r in matches)
    if s.casefold() in ('what do you remember' ,'show memory','show database','list memory'):
        rows=db.rows()
        return f'{len(rows)} saved records. '+', '.join(r['name'] for r in rows[:10])+'. Use the database for details.' if rows else 'Nothing saved yet, Captain.'
    return None

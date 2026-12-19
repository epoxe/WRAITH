"""Prepare short, conversational speech without reading markup or source URLs."""
import re, json

SPEECH_INSTRUCTIONS = (
    "You are speaking aloud in a real-time conversation, not writing a document. "
    "Always answer in natural, plain spoken English. Start with the answer. "
    "Normally use two to four short sentences; expand only when the Captain asks for detail. "
    "Use brief spoken transitions for comparisons or lists instead of tables or bullet points. "
    "Never use Markdown, asterisks, headings, code blocks, pipes, raw URLs, web addresses, "
    "bracketed citation markers, or footnote references in the spoken answer. "
    "For sourced information, mention the source by its human-readable name only when useful. "
    "Do not read or describe citation links. A short dry joke is welcome but never at the expense of clarity. "
    "If more detail is useful, offer it conversationally."
)

_DOMAIN = r'(?:www\.[^\s<>]+|(?:[\w-]+\.)+(?:com|org|net|edu|gov|io|co|dev|gg|wiki)(?:/[^\s<>]*)?)'
_LINK = re.compile(r'(!?)\[([^\]\n]*)\]\((?:[^()\n]|\([^()\n]*\))*\)')
_URL = re.compile(r'https?://[^\s<>\]\)]+|'+_DOMAIN, re.I)

def _link_label(match):
    label=match.group(2).strip()
    if match.group(1) or not label or _URL.fullmatch(label) or re.fullmatch(r'\d+|source(?:\s+\d+)?|citation|link|read more',label,re.I):
        return ''
    return label

def _table_row(line):
    line=line.strip().strip('|')
    return [x.strip() for x in line.split('|')]

def _punctuate(line):
    return line if not line or line[-1] in '.!?;:' else line+'.'

def speech_text(text, max_chars=1100):
    s=str(text or '').replace('\r\n','\n')
    s=re.sub(r'(?i)\bW\.R\.A\.I\.T\.H\.', 'Wraith',s).replace('Warfare & Reconnaissance','Warfare and Reconnaissance')
    # Local telemetry report stores raw structured data in the terminal.
    if s.startswith('Fresh telemetry: '):
        try:
            data=json.loads(s[len('Fresh telemetry: '):])
            if isinstance(data,dict):
                facts=[]
                def walk(obj,prefix=''):
                    if len(facts)>=8: return
                    if isinstance(obj,dict):
                        for key,val in obj.items():
                            walk(val,(prefix+' '+str(key)).strip())
                    elif isinstance(obj,(str,int,float,bool)) and obj is not None:
                        value=('yes' if obj else 'no') if isinstance(obj,bool) else str(obj)
                        facts.append(prefix.replace('_',' ')+': '+value)
                walk(data)
                s='Fresh ship telemetry is available. '+'. '.join(facts)+'.' if facts else 'Fresh ship telemetry is available. Details are in the terminal.'
        except (ValueError,TypeError):
            s='Fresh ship telemetry is available. Details are in the terminal.'
    # Code and link definitions are visual-only; the original response stays in the log.
    s=re.sub(r'```[\s\S]*?(?:```|$)|~~~[\s\S]*?(?:~~~|$)','',s)
    s=re.sub(r'^\s*\[[^\]\n]+\]:\s*\S+.*$', '', s, flags=re.M)
    s=_LINK.sub(_link_label,s)
    s=re.sub(r'\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b','',s)
    s=_URL.sub('',s)
    s=re.sub(r'(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?(?![\d.])','',s)
    s=re.sub(r'\ue200[^\ue201]*\ue201|【[^】\n]+】|\[(?:\^?\d+(?:\s*[,–-]\s*\d+)*|\^\w+|source\s*\d*|citation\s*\d*)\]','',s,flags=re.I)
    s=re.sub(r'\(\s*\)|\[\s*\]|<\s*>','',s)
    s=re.sub(r'(?m)^\s*(?:#{1,6}\s+|>\s*|[-*+]\s+|\d+[.)]\s+)','',s)
    s=re.sub(r'(?m)^\s*[-=_*]{3,}\s*$','',s)
    s=re.sub(r'(?<!\w)_+([^_\n]+)_+(?!\w)',r'\1',s)
    s=s.replace('*','').replace('`','').replace('~~','').replace('**','')
    lines=s.splitlines(); result=[]; i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line:
            i+=1;continue
        # Recognize a Markdown table by its separator row and verbalize data rows.
        if '|' in line and i+1<len(lines) and re.fullmatch(r'[\s|:\-]+',lines[i+1]) and '-' in lines[i+1]:
            i+=2
            while i<len(lines) and '|' in lines[i] and lines[i].strip():
                cells=[x for x in _table_row(lines[i]) if x]
                if cells: result.append(_punctuate(', '.join(cells)))
                i+=1
            continue
        if re.fullmatch(r'[\s|:\-]+',line):
            i+=1;continue
        line=re.sub(r'\s*\|\s*',', ',line).strip(' ,')
        if line: result.append(_punctuate(line))
        i+=1
    output=re.sub(r'\s+',' ',' '.join(result)).strip()
    output=re.sub(r'\s+([,.!?;:])',r'\1',output)
    if len(output)>max_chars:
        # Don't cut off in the middle of a word. Prefer the last complete sentence.
        excerpt=output[:max_chars+1]
        ends=list(re.finditer(r'[.!?](?:\s|$)',excerpt))
        cut=ends[-1].start()+1 if ends and ends[-1].start()>max_chars//2 else excerpt.rfind(' ')
        if cut<=0: cut=max_chars
        output=excerpt[:cut].rstrip(' ,;:') 
        output=_punctuate(output)+' The rest is in the terminal.'
    return output or 'The details are in the terminal.'

"""Conservative speech-to-command normalization for the local game router."""
import re
from core import normalize

# Only known action-verb inflections, not arbitrary stemming.
VERBS={'deploying':'deploy','retracting':'retract','extending':'extend',
       'lowering':'lower','raising':'raise','toggling':'toggle','switching':'switch',
       'changing':'change','entering':'enter','engaging':'engage','setting':'set',
       'requesting':'request','requests':'request','contacting':'contact','calling':'call',
       'hailing':'hail','opening':'open','putting':'put','bringing':'bring','dropping':'drop',
       'cycling':'cycle','wiping':'wipe'}
# Past tense can be a report rather than a request; don't treat it as an imperative.
BLOCK=re.compile(r"\b(?:not|no|don t|dont|never|cancel|stop|without|avoid|instead|or|and|then|if|unless|before|after|but|except|whether|because)\b")
QUERY=re.compile(r'^(?:why|how|what|when|where|which|is|are|did|do|does|will|should|would it|remember|forget|save|i|we|you|he|she|they|can i|could i)\b')

def command_phrase(text):
    raw=normalize(text)
    phrase=re.sub(r'^(?:hey )?(?:wraith |computer )?(?:(?:can|could|would) you )?(?:please )?','',raw)
    phrase=re.sub(r' (?:please|for me|right now|now)$','',phrase)
    phrase=re.sub(r'\b(?:the|my) ','',phrase)
    phrase=re.sub(r'\b(a t c|s c m|n a v)\b',lambda m:m[0].replace(' ',''),phrase)
    parts=phrase.split()
    if parts:parts[0]=VERBS.get(parts[0],parts[0])
    return ' '.join(parts)

def blocked(text):
    raw=normalize(text);phrase=command_phrase(text)
    return bool(BLOCK.search(raw) or QUERY.match(phrase))

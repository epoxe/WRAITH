"""Pure wake-word routing, tested separately from microphone hardware."""
import re
def wake_command(text,words,now,deadline=0):
    text=' '.join(re.findall(r"[a-z0-9]+",text.casefold()))
    if not text:return None,deadline
    for word in words:
        word=' '.join(re.findall(r"[a-z0-9]+",word.casefold()))
        for prefix in ('hey '+word,word):
            if text==prefix:return None,now+10
            if text.startswith(prefix+' '):return text[len(prefix)+1:],0
    if now<deadline:return text,0
    return None,0

"""Shared turn framing and output cleanup for Discord and MLX."""
import re

def prompt_tokens(enc,history,user):
    current=enc.encode('A: '+' '.join(user.split())+'\nB:')
    if len(current)>182:
        current=enc.encode('A: ...')+current[-175:]
    for a,b in reversed(history[-8:]):
        frame='A: '+' '.join(a.split())+'\nB: '+b.strip().replace('\n',' | ')+'\n'
        ids=enc.encode(frame)
        if len(current)+len(ids)>182:break
        current=ids+current
    return [enc.eot]+current

def finished(text):
    return '\n' in text or text.count('|')>=3 or '| |' in text or bool(re.search(r'([!?.])\1{3}$',text))

def tidy(text):
    parts=[]
    for part in text.split('\n')[0].split('|')[:3]:
        part=''.join(c for c in part if c.isprintable() and c!='�').strip()
        if not part:continue
        if re.search(r'(.)\1{9,}',part):part=re.sub(r'(.)\1{9,}',r'\1\1\1\1',part)
        words=part.casefold().split()
        if len(words)>5 and any(words[i:i+3]==words[i+3:i+6] for i in range(len(words)-5)):break
        if all(part.casefold()!=x.casefold() for x in parts):parts.append(part)
    return '\n'.join(parts)

def fresh(text,history):
    return bool(text) and all(text.casefold()!=b.casefold() for _,b in history[-2:])

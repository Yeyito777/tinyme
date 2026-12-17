import re, hashlib, unicodedata, os
from pathlib import Path

sensitive = re.compile(r"(?i)https?[:/]|www\.|discord\.gg|[\w.-]+\.(?:com|net|org|io|gg)\b|@|(?:\d[\s().+-]*){5}|\b(?:password|passwd|secret key|auth code|ssn|credit card|api key|home address|phone number|bank account|email address)\b|[a-z0-9_-]{30,}|<[#:]")
def phrases(text):
    words=re.findall(r"\w+",unicodedata.normalize('NFKC',text).casefold())
    for i in range(len(words)-4):
        span=' '.join(words[i:i+5])
        if len(span)>=24:
            yield hashlib.blake2s(span.encode(),digest_size=16).digest()
    for i in range(len(words)-6):
        yield hashlib.blake2s(' '.join(words[i:i+7]).encode(),digest_size=16).digest()

def allowed(text,blocked):
    normalized=unicodedata.normalize('NFKC',text)
    return bool(normalized.strip()) and not sensitive.search(normalized) and blocked.isdisjoint(phrases(normalized))

def load():
    raw=Path(__file__).with_name('private-phrases.bin').read_bytes()
    assert len(raw)>0 and len(raw)%16==0
    return {raw[i:i+16] for i in range(0,len(raw),16)}
if __name__=='__main__':
    import json
    os.umask(0o077)
    src=Path(os.environ['TINYME_MESSAGES'])
    blocked=set()
    tail=''
    for line in src.open():
        text=json.loads(line)['content']
        merged=tail+' '+text
        blocked.update(phrases(merged))
        tail=' '.join(merged.split()[-9:])
    if not blocked: raise ValueError('No indexable messages')
    Path(__file__).with_name('private-phrases.bin').write_bytes(b''.join(sorted(blocked)))
    print('Private phrase count:',len(blocked))

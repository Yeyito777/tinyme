from unittest import TestCase
from unittest.mock import patch
from brain import Brain
from tok import BPE
from messaging import prompt_tokens,fresh,tidy
import privacy
class Filters(TestCase):
    def test_phrase(self):
        fake="seven original words made entirely for this test"
        block=set(privacy.phrases(fake))
        self.assertFalse(privacy.allowed("SEVEN original words made entirely",block))
        self.assertFalse(privacy.allowed("a@foo.com",block))
        self.assertFalse(privacy.allowed("ＨＴＴＰＳ://example",block))
        self.assertFalse(privacy.allowed("４３４３４３３",block))
        self.assertTrue(privacy.allowed("see you soon",block))
    def test_old_index(self):
        from pathlib import Path
        block=privacy.load()
        old=Path('../backup/private-phrases.bin')
        if old.exists():
            raw=old.read_bytes()
            self.assertTrue(all(raw[j:j+16] in block for j in range(0,len(raw),16)))
    def test_reject(self):
        b=Brain.__new__(Brain)
        b.enc=BPE.load('tokenizer.json')
        b.blocked=set(privacy.phrases("one deliberately fictional sample for this test"))
        with patch.object(b,"sample",side_effect=['one deliberately fictional sample for this test','12345678','all good']):
            self.assertEqual(b.respond([],'hey'),'all good')
        with patch.object(b,"sample",return_value="https://example.org"):
            self.assertEqual(b.respond([],'hi'),'…')
    def test_turns(self):
        enc=BPE.load('tokenizer.json')
        hist=[('x'*500,'NO'),('i like blue','nice\nreally?')]
        out=prompt_tokens(enc,hist,'what color')
        self.assertEqual(enc.decode(out[1:]),'A: i like blue\nB: nice | really?\nA: what color\nB:')
        self.assertLessEqual(len(prompt_tokens(enc,hist,'@'*600)),183)
        self.assertEqual(tidy('hello | hello | bye\nA: secret'),'hello\nbye')
        self.assertFalse(fresh("HELLO",[("hi","hello")]))

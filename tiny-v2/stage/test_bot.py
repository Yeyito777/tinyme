import asyncio,unittest
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock,MagicMock
import bot,privacy
from brain import Brain
def msg(channel=1):
    return NS(id=32,guild=bot.GUILD,author=NS(bot=False,id=15),webhook_id=None,reference=None,mentions=[NS(id=bot.BOT_ID)],channel=NS(id=channel,typing=MagicMock()),content=f'<@{bot.BOT_ID}> hello there',reply=AsyncMock(return_value=NS(id=45)))
class Tests(unittest.IsolatedAsyncioTestCase):
    def test_guard(self):
        a='a sample sentence of seven consecutive words'
        block=set(privacy.phrases(a))
        self.assertFalse(privacy.allowed(a.upper()+'!',block))
        self.assertTrue(privacy.allowed('hey',block))
        for p in ('@here','https://abc','1234567','a@b.c'):
            self.assertFalse(privacy.allowed(p,block))
    async def test_address(self):
        m=msg()
        self.assertTrue(bot.address(m))
        m.mentions=[]
        self.assertFalse(bot.address(m))
        m.reference=NS(resolved=NS(author=NS(id=bot.BOT_ID)))
        self.assertTrue(bot.address(m))
        m.author.bot=True
        self.assertFalse(bot.address(m))
        m.author.bot=False
        m.guild=None
        self.assertFalse(bot.address(m))
        m.guild=NS(id=123)
        self.assertFalse(bot.address(m))
    async def test_real_model(self):
        bot.brain=Brain()
        a=msg()
        await bot.client.on_message(a)
        a.reply.assert_awaited_once()
        self.assertEqual(a.reply.await_args.kwargs['mention_author'],False)
        self.assertEqual(a.reply.await_args.kwargs['allowed_mentions'].to_dict()['parse'],[])
        self.assertEqual(bot.history[(1,15)][45][1][0][0],'hello there')
        b=msg();b.id=46;b.reply.return_value=NS(id=47);b.mentions=[];b.reference=NS(message_id=45,resolved=NS(author=NS(id=bot.BOT_ID)))
        b.content='How are you?'
        await bot.client.on_message(b)
        self.assertEqual(len(bot.history[(1,15)][47][1]),2)
        self.assertNotIn((2,15),bot.history)
        it=NS(channel_id=1,response=AsyncMock(),followup=AsyncMock())
        await bot.forget.callback(it)
        self.assertNotIn((1,15),bot.history)
        await bot.ask.callback(it,'Hello')
        it.followup.send.assert_awaited_once()
        self.assertNotIn((1,15),bot.history)
if __name__=='__main__':unittest.main()

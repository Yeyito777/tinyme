"""Run with python3 -B -m unittest discover -s tiny-v2/stage -p test_threads.py."""
from contextlib import nullcontext
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import AsyncMock, Mock, patch


def load_offline():
    discord = NS(
        Object=NS, Client=NS, Interaction=object, NotFound=LookupError,
        Forbidden=PermissionError, Intents=NS(none=NS),
        AllowedMentions=NS(none=object),
        utils=NS(escape_markdown=str, escape_mentions=str),
        app_commands=NS(Range=list, CommandTree=lambda _: NS(
            command=lambda **kw: lambda f: f)),
    )
    spec = importlib.util.spec_from_file_location(
        'offline_bot', Path(__file__).with_name('bot.py'))
    mod = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, discord=discord, brain=NS(Brain=object)):
        spec.loader.exec_module(mod)
    return mod


bot = load_offline()


def message(mid, user=1, channel=100, target=None, mention=True):
    return NS(
        id=mid, guild=bot.GUILD, author=NS(id=user, bot=False), webhook_id=None,
        channel=NS(id=channel, typing=nullcontext),
        reference=None if target is None else NS(
            channel_id=channel, message_id=target, resolved=None),
        mentions=[NS(id=bot.BOT_ID)] if mention else [], content=f'q{mid}',
        reply=AsyncMock(return_value=NS(id=1000 + mid)),
    )


class TestThreads(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        bot.history.clear()
        bot.brain = NS(respond=Mock(return_value='answer'))

    async def expect(self, m, *previous):
        bot.brain.respond.reset_mock()
        await bot.client.on_message(m)
        bot.brain.respond.assert_called_once_with(
            [(f'q{i}', 'answer') for i in previous], m.content)
        m.reply.assert_awaited_once_with(
            'answer', mention_author=False, allowed_mentions=bot.NO_PINGS)

    async def test_author_and_thread_isolation(self):
        await self.expect(message(1))
        await self.expect(message(2, user=2))
        await self.expect(message(3, channel=101))
        await self.expect(message(4), 1)
        await self.expect(message(5, user=2), 2)
        await self.expect(message(6, channel=101), 3)

    async def test_branch_and_uncached_reply(self):
        await self.expect(message(1))
        await self.expect(message(2), 1)
        await self.expect(message(3, target=1001, mention=False), 1)
        await self.expect(message(4), 1, 3)
        await self.expect(message(5, target=1002), 1, 2)
        await self.expect(message(6, target=3), 1, 3)

    async def test_foreign_and_unknown_targets(self):
        await self.expect(message(1))
        await self.expect(message(2, user=2))
        foreign = message(3, target=1002, mention=False)
        foreign.reference.resolved = NS(id=1002, author=NS(id=bot.BOT_ID))
        await self.expect(foreign)
        cross = message(4, target=1001)
        cross.reference.channel_id = 101
        await self.expect(cross)
        await self.expect(message(5, target=999))

    async def test_forget_all_users_in_one_channel_only(self):
        await self.expect(message(1))
        await self.expect(message(2, user=2))
        await self.expect(message(3, channel=101))
        interaction = NS(channel_id=100, response=NS(send_message=AsyncMock()))
        await bot.forget(interaction)
        self.assertEqual(list(bot.history), [(101, 1)])
        old = message(4, target=1001, mention=False)
        old.reference.resolved = NS(id=1001, author=NS(id=bot.BOT_ID))
        await self.expect(old)
        await self.expect(message(5, channel=101), 3)

    async def test_failed_reply_and_ask_do_not_change_history(self):
        await self.expect(message(1))
        failed = message(2)
        failed.reply.side_effect = PermissionError
        with self.assertLogs(level='WARNING'):
            await bot.client.on_message(failed)
        interaction = NS(response=NS(defer=AsyncMock()), followup=NS(send=AsyncMock()))
        await bot.ask(interaction, 'hello')
        bot.brain.respond.assert_called_with([], 'hello')
        await self.expect(message(3), 1)

    async def test_unaddressed_and_disallowed_messages(self):
        await self.expect(message(1))
        bot.brain.respond.reset_mock()
        for change in [dict(mentions=[]), dict(guild=None), dict(webhook_id=42),
                       dict(author=NS(id=1, bot=True))]:
            m = message(2)
            vars(m).update(change)
            await bot.client.on_message(m)
        bot.brain.respond.assert_not_called()

    async def test_bounded_memory(self):
        with patch.object(bot, 'MAX_CONVERSATIONS', 2):
            for i in range(1, 21):
                await self.expect(message(i), *range(max(1, i - 8), i))
            self.assertEqual(len(bot.history[(100, 1)]), 16)
            await self.expect(message(21, target=1001))
            await self.expect(message(22, user=2))
            await self.expect(message(23), 21)
            await self.expect(message(24, user=3))
            self.assertEqual(list(bot.history), [(100, 1), (100, 3)])


if __name__ == '__main__':
    unittest.main()

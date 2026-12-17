import asyncio,collections,logging,os,re
import discord
from discord import app_commands
from brain import Brain

GUILD=discord.Object(id=int(os.environ.get('TINYME_GUILD_ID','1')))
BOT_ID=int(os.environ.get('TINYME_BOT_ID','2'))
NO_PINGS=discord.AllowedMentions.none()
MAX_CONVERSATIONS = 256
MAX_REPLIES = 16
MAX_TURNS = 8

# Discord gives each thread its own channel ID. Only retain turns we actually
# sent. Fetching old messages from Discord would undo /forget.
history = collections.OrderedDict()


def ancestry(m):
    """Return (prior turns, known bot reply) for this user's branch."""
    replies = history.get((m.channel.id, m.author.id))
    if not replies:
        return (), False
    ref = m.reference
    if ref is None:
        return next(reversed(replies.values()))[1], False
    # Never fall back to the latest branch for an unknown or foreign reply.
    if getattr(ref, 'channel_id', m.channel.id) != m.channel.id:
        return (), False
    if getattr(ref, 'guild_id', None) not in (None, GUILD.id):
        return (), False
    target = getattr(ref, 'message_id', None) or getattr(getattr(ref, 'resolved', None), 'id', None)
    if target in replies:
        return replies[target][1], True
    for question, turns in replies.values():
        if target == question:
            return turns, False
    return (), False


def remember(m, reply, turns, prompt, answer):
    key = (m.channel.id, m.author.id)
    replies = history.setdefault(key, collections.OrderedDict())
    history.move_to_end(key)
    replies[reply.id] = (m.id, (*turns, (prompt, answer))[-MAX_TURNS:])
    if len(replies) > MAX_REPLIES:
        replies.popitem(last=False)
    if len(history) > MAX_CONVERSATIONS:
        history.popitem(last=False)


lock = asyncio.Lock()


def address(m):
    if getattr(m.guild, 'id', None) != GUILD.id or m.author.bot or m.webhook_id:
        return False
    if any(u.id == BOT_ID for u in m.mentions):
        return True
    if m.reference is None:
        return False
    resolved = getattr(m.reference, 'resolved', None)
    if getattr(getattr(resolved, 'author', None), 'id', None) == BOT_ID:
        return True
    # An uncached reply can still point at one of our sent messages.
    return resolved is None and ancestry(m)[1]


def clean(text):
    text=re.sub(fr'<@!?{BOT_ID}>','',text)
    text=re.sub(r'https?://\S+|<[@#:][^>]+>','',text)
    return ' '.join(text.split())[:640] or 'hi'

def render(text):
    return discord.utils.escape_markdown(discord.utils.escape_mentions(text))

class Bot(discord.Client):
    async def setup_hook(self):
        if self.user.id!=BOT_ID:raise RuntimeError('Wrong Discord application')
        synced=await tree.sync(guild=GUILD)
        logging.info('Guild commands ready %s',[c.name for c in synced])

    async def on_ready(self):
        g=self.get_guild(GUILD.id)
        logging.info('Ready as %s (%s), target guild %s',self.user.name,self.user.id,g.name if g else 'missing')
        if g:
            for ch in g.text_channels:
                perm=ch.permissions_for(g.me)
                if perm.view_channel and perm.send_messages and perm.read_message_history:
                    logging.info('Can reply in %s',ch.id)

    async def on_message(self,m):
        if not address(m):return
        async with lock:
            turns, _ = ancestry(m)
            prompt=clean(m.content)
            async with m.channel.typing():
                answer=await asyncio.to_thread(brain.respond,list(turns),prompt)
            try:
                reply = await m.reply(render(answer),mention_author=False,allowed_mentions=NO_PINGS)
            except (discord.Forbidden,discord.NotFound):
                logging.warning('No longer able to reply in %s',m.channel.id)
                return
            remember(m, reply, turns, prompt, answer)

intents=discord.Intents.none()
intents.guilds=True
intents.guild_messages=True
intents.message_content=True
client=Bot(intents=intents,allowed_mentions=NO_PINGS,max_messages=None)
tree=app_commands.CommandTree(client)

@tree.command(guild=GUILD,description="Ask tinyme without using this channel's history")
async def ask(interaction:discord.Interaction,question:app_commands.Range[str,1,600]):
    await interaction.response.defer(thinking=True)
    async with lock:
        answer=await asyncio.to_thread(brain.respond,[],clean(question))
    await interaction.followup.send(render(answer),allowed_mentions=NO_PINGS)

@tree.command(guild=GUILD,description="Clear tinyme's memory for this channel")
async def forget(interaction:discord.Interaction):
    async with lock:
        for key in list(history):
            if key[0] == interaction.channel_id:
                del history[key]
    await interaction.response.send_message("Forgot this channel's conversation.",ephemeral=True)

if __name__=='__main__':
    if GUILD.id <= 2 or BOT_ID <= 2:
        raise SystemExit('Set TINYME_GUILD_ID and TINYME_BOT_ID before connecting.')
    logging.basicConfig(level=logging.INFO,format='%(levelname)s %(message)s')
    brain=Brain()
    client.run(os.environ.pop('TINYME_DISCORD_BOT_TOKEN'),log_handler=None)

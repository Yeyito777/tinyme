import asyncio,collections,logging,os,re
import discord
from discord import app_commands
from brain import Brain

GUILD=discord.Object(id=int(os.environ.get('TINYME_GUILD_ID','1')))
BOT_ID=int(os.environ.get('TINYME_BOT_ID','2'))
NO_PINGS=discord.AllowedMentions.none()
history=collections.defaultdict(lambda:collections.deque(maxlen=8))
lock=asyncio.Lock()
def address(m):
    if getattr(m.guild,'id',None)!=GUILD.id or m.author.bot or m.webhook_id:return False
    ref=getattr(m.reference,'resolved',None)
    return any(u.id==BOT_ID for u in m.mentions) or getattr(getattr(ref,'author',None),'id',None)==BOT_ID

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
            turns=history[m.channel.id]
            prompt=clean(m.content)
            async with m.channel.typing():
                answer=await asyncio.to_thread(brain.respond,list(turns),prompt)
            try:
                await m.reply(render(answer),mention_author=False,allowed_mentions=NO_PINGS)
            except (discord.Forbidden,discord.NotFound):
                logging.warning('No longer able to reply in %s',m.channel.id)
                return
            turns.append((prompt,answer))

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
    async with lock:history.pop(interaction.channel_id,None)
    await interaction.response.send_message("Forgot this channel's conversation.",ephemeral=True)

if __name__=='__main__':
    raise SystemExit('Historical V1 client for offline tests. See tiny-v2/stage for deployment.')

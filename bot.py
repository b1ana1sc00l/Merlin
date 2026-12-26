import os
import discord
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN is missing. Add it to your .env file.")

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

class Merlin(commands.Bot):
    async def setup_hook(self):
        await self.load_extension("cogs.levelling")
        synced = await self.tree.sync()
        print(f"Synced {len(synced)} application commands.")

bot = Merlin(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"Merlin is online as {bot.user}.")

bot.run(TOKEN)

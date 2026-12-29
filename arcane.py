import logging
import os

import discord
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("arcane")

TOKEN = os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN is required.")

intents = discord.Intents.default()
intents.message_content = True
intents.members = True


class ArcaneBot(commands.Bot):
    async def setup_hook(self):
        await self.load_extension("cogs.levelling")
        synced = await self.tree.sync()
        log.info("Synced %s application commands.", len(synced))


bot = ArcaneBot(command_prefix="!", intents=intents, help_command=None)


@bot.event
async def on_ready():
    log.info("Arcane feature test bot online as %s.", bot.user)


if __name__ == "__main__":
    bot.run(TOKEN, log_handler=None)

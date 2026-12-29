import logging
import os

import discord
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("merlin")

TOKEN = os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN is required. Add it to your hosting environment variables.")

intents = discord.Intents.default()
intents.message_content = True


class MerlinBot(commands.Bot):
    async def setup_hook(self):
        await self.load_extension("content_filter")
        synced = await self.tree.sync()
        log.info("Synced %s application commands.", len(synced))


bot = MerlinBot(
    command_prefix="!",
    intents=intents,
    help_command=None,
)


@bot.event
async def on_ready():
    log.info("Merlin is online as %s (ID: %s).", bot.user, bot.user.id)


if __name__ == "__main__":
    bot.run(TOKEN, log_handler=None)

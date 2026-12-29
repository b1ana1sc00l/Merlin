import math
import random
import sqlite3
import time
from io import BytesIO
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont

DB_PATH = Path("merlin_data.sqlite3")
CARD_TEMPLATE_PATH = Path(__file__).with_name("merlin_card_template.png")
XP_COOLDOWN_SECONDS = 60
MIN_XP_PER_MESSAGE = 5
MAX_XP_PER_MESSAGE = 15
MAX_LEVEL_ROLES = 15

CARD_SIZE = (1536, 513)
USER_AVATAR_BOX = (263, 249, 198, 198)
BAR_BOX = (523, 333, 960, 54)
TEXT_WHITE = (250, 248, 255)
TEXT_PURPLE = (190, 137, 255)


def connect_db():
    connection = sqlite3.connect(DB_PATH)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS user_xp (
            guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            xp INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (guild_id, user_id)
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS guild_settings (
            guild_id INTEGER PRIMARY KEY,
            enabled INTEGER NOT NULL DEFAULT 1,
            announcement_channel_id INTEGER
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS level_roles (
            guild_id INTEGER NOT NULL,
            level INTEGER NOT NULL,
            role_id INTEGER NOT NULL,
            PRIMARY KEY (guild_id, level),
            UNIQUE (guild_id, role_id)
        )
    """)
    connection.commit()
    return connection


def level_from_xp(xp: int) -> int:
    return int(math.sqrt(max(0, xp) / 100))


def xp_for_level(level: int) -> int:
    return 100 * level * level


def load_card_font(size: int, bold: bool = False):
    font_name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    font_paths = [
        Path("/usr/share/fonts/truetype/dejavu") / font_name,
        Path("/usr/share/fonts/dejavu") / font_name,
    ]
    for font_path in font_paths:
        if font_path.exists():
            return ImageFont.truetype(str(font_path), size)
    return ImageFont.load_default()


def fit_text_font(text: str, max_width: int, starting_size: int, minimum_size: int = 42):
    for size in range(starting_size, minimum_size - 1, -2):
        font = load_card_font(size, bold=True)
        if font.getlength(text) <= max_width:
            return font
    return load_card_font(minimum_size, bold=True)


def make_progress_fill(width: int, height: int) -> Image.Image:
    fill = Image.new("RGBA", (max(1, width), height), (0, 0, 0, 0))
    pixels = fill.load()
    for x in range(fill.width):
        amount = x / max(1, fill.width - 1)
        red = int(117 + 70 * amount)
        green = int(67 + 43 * amount)
        blue = int(226 + 27 * amount)
        for y in range(height):
            pixels[x, y] = (red, green, blue, 255)

    mask = Image.new("L", fill.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, fill.width - 1, height - 1),
        radius=height // 2,
        fill=255,
    )
    fill.putalpha(mask)

    glow = Image.new("RGBA", fill.size, (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    for x, y, radius in (
        (int(fill.width * 0.18), int(height * 0.25), 2),
        (int(fill.width * 0.48), int(height * 0.68), 2),
        (int(fill.width * 0.76), int(height * 0.32), 2),
    ):
        glow_draw.ellipse(
            (x - radius, y - radius, x + radius, y + radius),
            fill=(255, 239, 255, 115),
        )
    fill.alpha_composite(glow)
    return fill


class Levelling(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.cooldowns = {}
        with connect_db():
            pass

    def is_enabled(self, guild_id: int) -> bool:
        with connect_db() as db:
            row = db.execute(
                "SELECT enabled FROM guild_settings WHERE guild_id = ?",
                (guild_id,)
            ).fetchone()
        return True if row is None else bool(row[0])

    async def create_level_card(self, member: discord.Member, xp: int, level: int, rank: int):
        if not CARD_TEMPLATE_PATH.exists():
            raise FileNotFoundError(
                "merlin_card_template.png is missing from Merlin's folder."
            )

        card = Image.open(CARD_TEMPLATE_PATH).convert("RGBA")
        if card.size != CARD_SIZE:
            raise ValueError(
                f"Card template must be {CARD_SIZE[0]}x{CARD_SIZE[1]} pixels; "
                f"the supplied file is {card.width}x{card.height}."
            )

        # Clear only the example text and sample progress fill from the mockup.
        # The uploaded background, nebula, stars, borders, Merlin portrait and
        # decorative line remain untouched.
        draw = ImageDraw.Draw(card)
        dark_text_area = card.getpixel((750, 195))
        draw.rectangle((515, 101, 1370, 195), fill=dark_text_area)
        dark_stats_area = card.getpixel((750, 305))
        draw.rectangle((520, 232, 1380, 306), fill=dark_stats_area)
        bar_background = card.getpixel((1400, 355))
        draw.rounded_rectangle((530, 334, 1477, 386), radius=26, fill=bar_background)

        avatar_bytes = await member.display_avatar.read()
        avatar = Image.open(BytesIO(avatar_bytes)).convert("RGB")

        side = min(avatar.size)
        left = (avatar.width - side) // 2
        top = (avatar.height - side) // 2
        avatar = avatar.crop((left, top, left + side, top + side))
        avatar = avatar.resize(
            (USER_AVATAR_BOX[2], USER_AVATAR_BOX[3]),
            Image.Resampling.LANCZOS,
        )

        avatar_mask = Image.new("L", avatar.size, 0)
        ImageDraw.Draw(avatar_mask).ellipse(
            (0, 0, avatar.width - 1, avatar.height - 1),
            fill=255,
        )
        card.paste(avatar, (USER_AVATAR_BOX[0], USER_AVATAR_BOX[1]), avatar_mask)

        draw = ImageDraw.Draw(card)
        username = member.display_name
        username_font = fit_text_font(username, 820, 74, 34)
        draw.text((526, 108), username, font=username_font, fill=TEXT_WHITE)

        current_level_xp = xp_for_level(level)
        next_level_xp = xp_for_level(level + 1)
        progress_xp = max(0, xp - current_level_xp)
        required_xp = max(1, next_level_xp - current_level_xp)
        progress_fraction = min(1.0, progress_xp / required_xp)

        stat_font = load_card_font(46)
        value_font = load_card_font(48, bold=True)

        draw.text((530, 245), "Level:", font=stat_font, fill=TEXT_WHITE)
        draw.text((690, 245), str(level), font=value_font, fill=TEXT_PURPLE)

        draw.text((805, 245), "XP:", font=stat_font, fill=TEXT_WHITE)
        xp_text = f"{progress_xp:,} / {required_xp:,}"
        draw.text((900, 245), xp_text, font=fit_text_font(xp_text, 250, 48, 30), fill=TEXT_PURPLE)

        draw.text((1155, 245), "Rank:", font=stat_font, fill=TEXT_WHITE)
        draw.text((1300, 245), str(rank), font=value_font, fill=TEXT_PURPLE)

        bar_x, bar_y, bar_width, bar_height = BAR_BOX
        fill_width = max(0, int(bar_width * progress_fraction))
        if fill_width:
            fill = make_progress_fill(fill_width, bar_height)
            card.alpha_composite(fill, (bar_x, bar_y))

        output = BytesIO()
        card.convert("RGB").save(output, format="PNG", optimize=True)
        output.seek(0)
        return output

    async def update_level_roles(self, member: discord.Member, level: int):
        with connect_db() as db:
            rows = db.execute(
                "SELECT level, role_id FROM level_roles WHERE guild_id = ? ORDER BY level",
                (member.guild.id,)
            ).fetchall()

        eligible = [(required_level, role_id) for required_level, role_id in rows
                    if level >= required_level]
        if not eligible:
            return

        highest_role_id = eligible[-1][1]
        configured_role_ids = {role_id for _, role_id in rows}
        roles_to_remove = [
            role for role in member.roles
            if role.id in configured_role_ids and role.id != highest_role_id
        ]
        highest_role = member.guild.get_role(highest_role_id)

        try:
            if roles_to_remove:
                await member.remove_roles(*roles_to_remove, reason="Merlin level role update")
            if highest_role and highest_role not in member.roles:
                await member.add_roles(highest_role, reason="Merlin level-up reward")
        except discord.Forbidden:
            print(f"Missing role permissions in {member.guild.name}.")
        except discord.HTTPException as error:
            print(f"Could not update level roles: {error}")

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or message.guild is None:
            return
        if not self.is_enabled(message.guild.id):
            return

        key = (message.guild.id, message.author.id)
        now = time.monotonic()
        if now - self.cooldowns.get(key, 0) < XP_COOLDOWN_SECONDS:
            return
        self.cooldowns[key] = now

        gained = random.randint(MIN_XP_PER_MESSAGE, MAX_XP_PER_MESSAGE)
        with connect_db() as db:
            old_row = db.execute(
                "SELECT xp FROM user_xp WHERE guild_id = ? AND user_id = ?",
                key
            ).fetchone()
            old_xp = old_row[0] if old_row else 0
            new_xp = old_xp + gained
            db.execute("""
                INSERT INTO user_xp (guild_id, user_id, xp)
                VALUES (?, ?, ?)
                ON CONFLICT(guild_id, user_id) DO UPDATE SET xp = excluded.xp
            """, (message.guild.id, message.author.id, new_xp))
            setting = db.execute(
                "SELECT announcement_channel_id FROM guild_settings WHERE guild_id = ?",
                (message.guild.id,)
            ).fetchone()

            rank = db.execute(
                "SELECT COUNT(*) FROM user_xp WHERE guild_id = ? AND xp > ?",
                (message.guild.id, new_xp)
            ).fetchone()[0] + 1

        old_level = level_from_xp(old_xp)
        new_level = level_from_xp(new_xp)
        if new_level > old_level and isinstance(message.author, discord.Member):
            await self.update_level_roles(message.author, new_level)
            channel = None
            if setting and setting[0]:
                channel = message.guild.get_channel(setting[0])
            if channel is None:
                channel = message.channel
            try:
                card = await self.create_level_card(message.author, new_xp, new_level, rank)
                await channel.send(
                    file=discord.File(card, filename="merlin-level-up.png")
                )
            except (discord.Forbidden, discord.HTTPException, OSError, ValueError) as error:
                print(f"Could not create or send Merlin level-up card: {error}")

    @app_commands.command(name="level", description="Check your level or another member's level.")
    @app_commands.describe(member="The member whose level you want to check.")
    async def level(self, interaction: discord.Interaction, member: discord.Member = None):
        if interaction.guild is None:
            await interaction.response.send_message("This command can only be used in a server.", ephemeral=True)
            return
        target = member or interaction.user
        with connect_db() as db:
            row = db.execute(
                "SELECT xp FROM user_xp WHERE guild_id = ? AND user_id = ?",
                (interaction.guild.id, target.id)
            ).fetchone()
        xp = row[0] if row else 0
        current_level = level_from_xp(xp)
        next_level_xp = xp_for_level(current_level + 1)
        progress = xp - xp_for_level(current_level)
        needed = next_level_xp - xp_for_level(current_level)
        embed = discord.Embed(title=f"{target.display_name}'s level", color=discord.Color.blurple())
        embed.add_field(name="Level", value=str(current_level))
        embed.add_field(name="XP", value=f"{xp:,}")
        embed.add_field(name="Progress", value=f"{progress:,} / {needed:,} XP")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="levelrole_add", description="Set a role reward for a level.")
    @app_commands.checks.has_permissions(manage_guild=True)
    @app_commands.describe(level="The level required.", role="The role to award.")
    async def levelrole_add(self, interaction: discord.Interaction, level: app_commands.Range[int, 0, 10000], role: discord.Role):
        if interaction.guild is None:
            await interaction.response.send_message("Use this command in a server.", ephemeral=True)
            return
        with connect_db() as db:
            count = db.execute(
                "SELECT COUNT(*) FROM level_roles WHERE guild_id = ?",
                (interaction.guild.id,)
            ).fetchone()[0]
            existing = db.execute(
                "SELECT role_id FROM level_roles WHERE guild_id = ? AND level = ?",
                (interaction.guild.id, level)
            ).fetchone()
            if not existing and count >= MAX_LEVEL_ROLES:
                await interaction.response.send_message(
                    f"You can configure up to {MAX_LEVEL_ROLES} level roles.", ephemeral=True
                )
                return
            db.execute("""
                INSERT INTO level_roles (guild_id, level, role_id)
                VALUES (?, ?, ?)
                ON CONFLICT(guild_id, level) DO UPDATE SET role_id = excluded.role_id
            """, (interaction.guild.id, level, role.id))
        await interaction.response.send_message(
            f"{role.mention} will be awarded at level **{level}**. Role names can be changed later; Merlin tracks the role ID."
        )

    @app_commands.command(name="levelrole_remove", description="Remove a configured level reward.")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def levelrole_remove(self, interaction: discord.Interaction, level: app_commands.Range[int, 0, 10000]):
        if interaction.guild is None:
            await interaction.response.send_message("Use this command in a server.", ephemeral=True)
            return
        with connect_db() as db:
            cursor = db.execute(
                "DELETE FROM level_roles WHERE guild_id = ? AND level = ?",
                (interaction.guild.id, level)
            )
        if cursor.rowcount:
            await interaction.response.send_message(f"Removed the level **{level}** role reward.")
        else:
            await interaction.response.send_message(f"There wasn't a configured role for level **{level}**.", ephemeral=True)

    @app_commands.command(name="levelroles", description="List configured level role rewards.")
    async def levelroles(self, interaction: discord.Interaction):
        if interaction.guild is None:
            await interaction.response.send_message("Use this command in a server.", ephemeral=True)
            return
        with connect_db() as db:
            rows = db.execute(
                "SELECT level, role_id FROM level_roles WHERE guild_id = ? ORDER BY level",
                (interaction.guild.id,)
            ).fetchall()
        if not rows:
            await interaction.response.send_message("No level roles have been configured yet.")
            return
        lines = []
        for level, role_id in rows:
            role = interaction.guild.get_role(role_id)
            lines.append(f"Level **{level}** — {role.mention if role else f'Role ID {role_id} (not found)'}")
        await interaction.response.send_message("\n".join(lines))

    @app_commands.command(name="levelchannel", description="Set the channel for level-up announcements.")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def levelchannel(self, interaction: discord.Interaction, channel: discord.TextChannel = None):
        if interaction.guild is None:
            await interaction.response.send_message("Use this command in a server.", ephemeral=True)
            return
        with connect_db() as db:
            db.execute("""
                INSERT INTO guild_settings (guild_id, announcement_channel_id)
                VALUES (?, ?)
                ON CONFLICT(guild_id) DO UPDATE SET announcement_channel_id = excluded.announcement_channel_id
            """, (interaction.guild.id, channel.id if channel else None))
        message = f"Level-up announcements will go to {channel.mention}." if channel else "Level-up announcements will be sent in the channel where the level-up happens."
        await interaction.response.send_message(message)

    @app_commands.command(name="xpenable", description="Enable or disable XP earning in this server.")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def xpenable(self, interaction: discord.Interaction, enabled: bool):
        if interaction.guild is None:
            await interaction.response.send_message("Use this command in a server.", ephemeral=True)
            return
        with connect_db() as db:
            db.execute("""
                INSERT INTO guild_settings (guild_id, enabled)
                VALUES (?, ?)
                ON CONFLICT(guild_id) DO UPDATE SET enabled = excluded.enabled
            """, (interaction.guild.id, int(enabled)))
        state = "enabled" if enabled else "disabled"
        await interaction.response.send_message(f"XP earning is now **{state}** in this server.")

    @levelrole_add.error
    @levelrole_remove.error
    @levelchannel.error
    @xpenable.error
    async def admin_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.MissingPermissions):
            message = "You need the **Manage Server** permission to use that command."
        else:
            message = "Something went wrong while running that command."
            print(f"Slash command error: {error}")
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Levelling(bot))

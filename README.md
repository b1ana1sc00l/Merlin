# Merlin — Arcane branch

This branch contains Merlin's XP and levelling system.

## Features
- Random 5–15 XP per eligible message
- 60-second XP cooldown per member per server
- Level curve: 100 × level² total XP
- Persistent SQLite storage
- Level role rewards tracked by role ID, so changing role names or fonts will not break them
- Level-up announcements

## Setup
1. Install Python 3.11 or newer.
2. Install dependencies with `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and add your Discord bot token.
4. Enable Message Content Intent and Server Members Intent in the Discord Developer Portal.
5. Run `python bot.py`.

The bot needs permission to view messages, send messages, use application commands, and manage roles. Its highest role must be above the level roles it assigns.

## Commands
- `/level [member]`
- `/levelrole_add level role`
- `/levelrole_remove level`
- `/levelroles`
- `/levelchannel [channel]`
- `/xpenable enabled`

The database file `merlin_data.sqlite3` is created automatically on first run. Keep it persistent between restarts.

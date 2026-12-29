# Arcane feature branch

This branch develops the Arcane levelling feature for the combined Merlin Discord bot.

## Feature

- Random 5–15 XP per eligible message
- 60-second XP cooldown per member per server
- Level curve: 100 × level² total XP
- Persistent SQLite storage
- Level role rewards tracked by role ID
- Level-up announcements

## Development test

The feature can be tested by itself with `python arcane.py`, using the same single bot application token. In production, do **not** run this branch separately: integrate the `cogs/levelling.py` extension into `main` and run `python main.py`.

Install the shared dependencies from the repository's `main` branch. Set `DISCORD_TOKEN`, enable Message Content Intent and Server Members Intent, and ensure the bot has the permissions required for its configured features.

## Commands

- `/level [member]`
- `/levelrole_add level role`
- `/levelrole_remove level`
- `/levelroles`
- `/levelchannel [channel]`
- `/xpenable enabled`

The extension creates `merlin_data.sqlite3` automatically. Keep the database on persistent host storage.

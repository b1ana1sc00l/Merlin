# Merlin — combined Discord bot

This is the integration branch. It runs **one Discord bot account in one process** and loads features developed on the feature branches.

## Branches

- `main`: shared startup, dependencies, and the integrated bot.
- `Arcane`: XP, levels, level roles, and level-up announcements.
- `Merlin`: AI-assisted content filtering, moderator review buttons, and filter configuration.

Feature branches are development sources, not separate production bot processes. Their extensions must be integrated into `main`.

## Hosting setup

1. Use Python 3.11 or newer.
2. Install dependencies with `pip install -r requirements.txt`.
3. Add the environment variables below to the hosting panel.
4. Enable **Message Content Intent** and **Server Members Intent** for the Discord application.
5. Set the startup command to `python main.py`.

Required:
- `DISCORD_TOKEN`: token for the single combined Discord bot.
- `GROQ_API_KEY`: API key for the AI content filter.

Optional:
- `GROQ_MODEL`: defaults to `llama-3.3-70b-versatile`.
- `MERLIN_FILTER_DB`: defaults to `merlin_filter.sqlite3`.

## Permissions

The bot needs permission to view channels, read message history, send messages, embed links, use application commands, and manage roles if level-role rewards are enabled. Its highest role must be above any roles it awards.

## Persistent data

Levelling uses `merlin_data.sqlite3`. Content filtering uses `merlin_filter.sqlite3` by default. Configure persistent storage on the host so both databases survive restarts.

## Development workflow

Develop each purpose on its own feature branch. When a feature is ready, integrate its extension and any required assets into `main`. Keep shared startup, dependency, and integration changes on `main`. Run only `main.py` in production.

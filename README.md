# Merlin

Standalone discord.py 2.x content-filter extension. It is separate from Arcane and does not modify Arcane's files.

## Install
Install the shared project dependencies from the repository root:

```bash
python -m pip install -r requirements.txt
```

Load the extension with: `await bot.load_extension("content_filter")`

## Required configuration
Merlin's AI filter **requires a Groq API key**. Set these environment variables in your hosting provider (or local .env file):

- `GROQ_API_KEY` — required; keep it secret and never commit the real value.
- `GROQ_MODEL` — optional; defaults to `llama-3.3-70b-versatile`.
- `MERLIN_FILTER_DB` — optional SQLite database path.

If `GROQ_API_KEY` is missing, the extension will refuse to load. The `.env.example` file contains placeholders only.

## What Groq adds
For messages in configured-filter servers, Merlin uses Groq as an AI second-pass classifier to look for multilingual equivalents, transliterations, disguised spellings and context. Local Unicode/obfuscation matching runs first. Light mode asks for strong evidence; strict mode is broader. AI classification is probabilistic and can make mistakes; moderators make the final decision.

**Privacy and usage:** message text (up to 3,500 characters) and the server's configured blocked-term list are sent to Groq for classification when local matching has not already found a match. Do not enable this without informing server members and checking the current Groq terms and privacy documentation. API usage may incur limits or costs.

## Configure
Use `/filter setup` to select a moderator report channel. Then use `/filter mode` (light or strict), `/filter add`, `/filter remove`, `/filter list`, `/filter allow_version`, `/filter exclude_user`, `/filter exclude_role`, `/filter exclude_channel`, `/filter exclude_command`, `/filter exclusions` and `/filter include`.

Flagged messages remain visible until a moderator acts. Review buttons can delete the reported message, add the detected spelling as a blocked term, allow the author, dismiss only this report's version, permanently allow that normalized version, or ignore the report. Decisions and moderator IDs are stored in SQLite. Pending review buttons are restored after restart.

## Important limitations
Groq is not a perfect detector and should not be treated as an automatic moderation authority. API failures are logged and fail open (the message is not automatically deleted). Prefix-command exclusions are checked before message scanning. Slash commands are not message events and are not scanned by this listener. The allow-version button dismisses only the current report; Always allow persists an exception. Test with harmless sample terms in a private server before enabling broadly.

# Merlin

Standalone discord.py 2.x content-filter extension. It is separate from Arcane and does not modify Arcane's files.

## Install
Run: python -m pip install -r requirements.txt

Load the extension with: await bot.load_extension("content_filter")

Enable Message Content Intent in the Discord Developer Portal and in your bot code. The bot needs View Channels, Send Messages, Embed Links, Read Message History and Manage Messages permissions. Moderators need Manage Messages to use review buttons.

## Configure
Use /filter setup to select a moderator report channel. Then use /filter mode (light or strict), /filter add, /filter remove, /filter list, /filter allow_version, /filter exclude_user, /filter exclude_role and /filter exclude_channel.

Flagged messages remain visible until a moderator acts. Review buttons can delete the reported message, add the detected version to the blocklist, allow the author, allow the detected version, or ignore the report. Decisions and moderator IDs are stored in SQLite. Pending review buttons are restored after restart.

## Limitations
Matching is deterministic: Unicode compatibility normalisation, removal of punctuation/spacing/zero-width characters, a small set of Greek/Cyrillic lookalikes, and repeated-letter tolerance in strict mode. It is not a guaranteed multilingual or semantic detector. The allow-version list stores normalised text, so punctuation and spacing differences that normalise identically share an exception. Slash-command exclusion is not implemented because slash commands are interactions rather than message content. No message content is sent to an external AI service. Test with harmless sample terms in a private server before enabling broadly.

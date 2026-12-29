# Suno

Tested in December 2026 on a paid plan, from Claude Code. Prices can change, so ask `audio-costs` first.

## Connect

Suno has its own MCP server: `https://api.suno.com/mcp`. The user signs in once.

- Claude: add it as a custom connector with that address, then restart the session.
- Codex: `codex mcp add suno --url https://api.suno.com/mcp`, then `codex mcp login suno`. We did not test this.

Tool names below have a prefix that depends on the app.

## Tools

| Tool | What it does | Price when tested |
|---|---|---|
| `audio-create` | 2 songs from `lyrics`, `style`, `title`, `duration` | 10 credits |
| `audio-wait` | waits for the songs, usually under a minute | free |
| `audio-lyrics-alignment` | the time of every word | free |
| `audio-analysis` | beats, sections, key, tempo | free |
| `audio-listen` | answers questions about the sound | free |
| `audio-stems-create`, mode `two` | voice and music, 2 takes | 10 credits |
| `audio-download` | the file | 1 download per song, after that its stems are free |

Ask the user before each call that has a price. `audio-download` also uses up one of the monthly downloads.

## Good to know

- Save the full reply of `audio-lyrics-alignment` to a file and pass it to `RUN align --suno FILE`. Status `processing` means ask again later. Status `unavailable` means use `RUN align` without it.
- The words come in pieces ("Some" + "body"). The script joins them.
- Do not trust `audio-listen` about who sings. It was wrong in both of our tests. Use `RUN voice who`, then ask the user.
- The beats from `audio-analysis` are good places for cuts.
- To replace one section, call `audio-create` with the song in `reference_audio_ids` and say the change in `description`. We did not test this.
- A player appears only in apps that can show one. In a terminal, give the user the song link.

## Rights

Read the current [terms](https://suno.com/terms). When we checked, a song made on the free plan was for personal use only, songs for commercial use had to be downloaded through Suno's own channel, and removing the watermark or metadata was not allowed.

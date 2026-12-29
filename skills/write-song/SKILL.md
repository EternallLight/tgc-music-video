---
name: write-song
description: Write lyrics and a style prompt, generate a song with an AI song service, choose the best take and fix weak places. Use for "write a song", "generate a song", "make a track about", "fix this line of the song". Works with Suno through its MCP server and with any other service by hand.
---

# Write and generate a song

`RUN` means the full path of `scripts/run`, two folders above this file. Stay in the user's project folder.

A finished audio file from any place is a valid result of this step. If the user has one, skip to the checks at the end.

## 1. Agree on the idea

Ask for the theme, language, genre, singers, length and mood, but only for what is missing.

## 2. Write the lyrics

- Write to be sung. Count the syllables of matching lines, and keep the stress of each word where a speaker would put it.
- Put the main thought into a short chorus that can come back.
- Use section tags on their own row, for example `[Verse 1: soft female voice, piano]`.
- Read each line aloud in your head. Replace groups of consonants that are hard to sing, and words that can be misheard as something else.
- Do not copy lines or melodies from existing songs, and do not ask for the voice of a real artist.

Show the lyrics. **Go on only after the user approves them.**

## 3. Write the style prompt

Name the genre, tempo, main instruments, voices, and how the song grows. Describe a sound, not an artist.

## 4. Generate

Say what you will make, how many takes, and the price. **Generate only after the user agrees to that price.** One yes covers only the number of takes you named.

- Suno: read [suno.md](references/suno.md).
- Another service: give the user the lyrics and the style prompt to paste. The service must return a full audio file. Separate voice files and word times are useful but not needed.

## 5. Choose a take

Let the user listen to every take. If your app cannot play it, give the link or open the file. Ask about the voice, the words and the ending. Do not choose for them.

Check the approved take:

- Every line is sung, in the right order, and with the right words. After the voice is separated (`separate-vocals`), `RUN align --hear` writes down what a speech model hears (see `sync-lyrics`). Treat differences as questions, because the model mishears singing too.
- The voices are the ones you asked for. Song services do not always follow singer tags.
- The end is not cut off.

For one bad line, first try to replace that section only. A new full take changes everything else too.

## 6. Save it

Put the file into the project folder as it was downloaded, and set `song` in `clip.json`. Keep its metadata and watermark. Tell the user which plan and terms the song falls under, because a free plan often allows only personal use.

If the song changes later, run `RUN mv status`, split the voice again, time the lyrics again, and run `RUN voice changed` before paying for new shots.

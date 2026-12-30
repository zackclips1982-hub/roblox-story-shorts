# Roblox Story Shorts

A [Claude Code](https://claude.com/claude-code) skill that makes finished, original, narrated blocky-3D story Shorts on your own computer: story, script, voice, 3D animation, captions, sound, editing and quality checks. Free and local: no paid services, no API keys, no footage from anyone else.

![Shots from a video made by this skill](docs/preview.jpg)

## Install

Send Claude Code this message:

```
Install this skill: https://github.com/zackclips1982-hub/roblox-story-shorts
```

Claude installs everything, tests it and makes your first video. Later, type:

```
/roblox-story-shorts make the next video
```

## For Claude: installation steps

The user asked for this skill to be installed. Work at low effort and ask no questions beyond normal permission prompts.

1. Download and run the installer. It takes 5-20 minutes, mostly downloads, so **run it in the background** and wait for it to finish.

   Windows (PowerShell; Git is not needed):
   ```powershell
   $d = "$env:TEMP\rss-install"; New-Item -ItemType Directory -Force $d | Out-Null; curl.exe -fsSL -o "$d\s.zip" https://github.com/zackclips1982-hub/roblox-story-shorts/archive/refs/heads/main.zip; Expand-Archive -Force "$d\s.zip" $d; powershell -NoProfile -ExecutionPolicy Bypass -File "$d\roblox-story-shorts-main\install.ps1"
   ```
   macOS or Linux:
   ```bash
   d="$(mktemp -d)" && curl -fsSL https://github.com/zackclips1982-hub/roblox-story-shorts/archive/refs/heads/main.tar.gz | tar xz -C "$d" && bash "$d/roblox-story-shorts-main/install.sh"
   ```
2. It ends with `INSTALLED` and the paths `SKILL`, `PYTHON` and `VIDEOS`. If it ends with `INSTALL FAILED`, do what its `FIX` line says and run it again; finished steps are kept. Still failing: read [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md).
3. The new slash command may only appear in the next session, so read the file named in the `SKILL` line now and follow "make the next video" to produce the first video.

## What the installer does

| Step | Details |
|---|---|
| Computer | Detects system, processor, memory, disk space and graphics chip |
| Software | [uv](https://docs.astral.sh/uv/), a private Python 3.12, FFmpeg |
| Voice | [Kokoro](https://github.com/hexgrad/kokoro) voice Adam, +5 semitones, 1.2x speed, pauses set for about 3.7 words per second |
| Benchmark | Tries every video encoder that works here and keeps the fastest |
| Test | Makes and checks a tiny video before reporting success |

It writes to `~/.roblox-story-shorts` (about 1.5 GB), `~/.claude/skills/roblox-story-shorts` and `~/RobloxStoryShorts` (your videos), and may install FFmpeg and uv with your package manager. The model file is checked against a fixed SHA-256 hash.

## Requirements

| | |
|---|---|
| System | Windows 10/11 x64, Linux x64, or macOS on Apple silicon |
| Graphics | OpenGL 3.3, including ordinary laptop chips. Without a graphics chip it works but is very slow |
| Memory, disk | 8 GB, 3 GB free |

Developed and used on Windows. Clean installs on Windows and Linux are tested automatically with GitHub Actions. macOS support is written but **not verified yet**; reports are welcome.

## Speed

On a 2019 laptop (Intel i5-8365U, UHD 620 graphics) an 81-second 1080x1920 video at 60 fps takes about 10 minutes after the story is written. Faster graphics chips take less. Claude only writes one story file and looks at one picture, so little usage is needed.

## Using it

- `/roblox-story-shorts make the next video`: new original story, finished video.
- `/roblox-story-shorts` with your own script or idea: keeps your words.
- "Update the roblox-story-shorts skill": installs the newest release. Videos and history stay.

If something stops, ask again: finished voice lines and shots are reused.

## How it works

Claude writes a story as JSON ([format and story rules](reference.md), [example](examples/one-lie.json)). `run.py` then checks it, records the voice, times every word, tests each camera for blocked faces, renders each shot with a small OpenGL engine, adds synthesized sound and music, joins everything and checks the result.

## Uninstall

Delete `~/.claude/skills/roblox-story-shorts` and `~/.roblox-story-shorts`. Your videos in `~/RobloxStoryShorts` are separate.

## Licence

Code and included example: [MIT](LICENSE). Included voice data and font: see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Changes: [CHANGELOG.md](CHANGELOG.md).

Not affiliated with, endorsed by or sponsored by Roblox Corporation. "Roblox" is its trademark and is used only to describe the visual style. No Roblox assets are included. You are responsible for what you publish and for following each platform's rules, including on AI-generated content.

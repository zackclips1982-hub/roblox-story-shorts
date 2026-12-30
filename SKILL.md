---
name: roblox-story-shorts
description: Makes a finished, original, narrated blocky 3D story Short (1080x1920) on this computer - story, script, Kokoro voice, 3D animation, captions, sound, quality checks. Use for "/roblox-story-shorts make the next video", a blocky/Roblox-style story short, a given story in this style, resuming one, or updating this skill.
effort: low
---
# Roblox Story Shorts

Local and free. Your only creative work is one story JSON file; scripts do the rest. Work at low effort (medium only for an error that stays after one fix). No subagents, no web search, no paid services, do not open the finished video or old projects. Never publish. Do not ask questions; choose.

Commands (this file's folder is SKILL):
- Windows PowerShell: `& "$env:USERPROFILE\.roblox-story-shorts\env\Scripts\python.exe" "SKILL\run.py" ...`
- macOS, Linux: `~/.roblox-story-shorts/env/bin/python "SKILL/run.py" ...`

If RSS_DATA is set, use that folder in place of `~/.roblox-story-shorts`. If Python is missing or `run.py` cannot start, run `install.ps1` or `install.sh` in SKILL. Videos and drafts are in `~/RobloxStoryShorts`.

## "make the next video"
1. If the user has usage or cooldown rules (memory, CLAUDE.md), check them first and obey them.
2. A story in `~/RobloxStoryShorts/drafts` that has no finished video in `Shorts`? Go to step 5 with it.
3. `run.py idea 3` prints fresh ingredients and used titles. Pick one set (or ignore them for a better idea) and invent an original story. Never retell a used title or a story you know from a video, book or film.
4. Read `reference.md` in SKILL once, then write the story to `~/RobloxStoryShorts/drafts/<name>.json`.
5. `run.py make <file>`, in the background (often 10-20 minutes). It checks the JSON first and lists every mistake at once; fix those with small edits and run again.
6. It ends with PASSED or FAILED. If it stops, run the same command: finished voice lines and shots are reused, and after an edit only changed shots render again.
7. While it renders, look once at `sheet.jpg` (one picture per shot) in the video's folder. Fix only shots that tell the story wrongly or hide a face, then run `make` again.
8. Reply briefly: path of the mp4, length, quality result, `seconds_spent.total`, any warning.

`check` in place of `make` stops before rendering. `--width 540` makes a draft. When the user gives a script, keep their words and only add shots.
If a quality check fails: pace, change `pause` values; length, cut or add lines; hidden faces, change that shot's `cam`.

## Update or repair
Only when the user asks for an update: `run.py update` (`--check` only looks). Repair: run `install.ps1` or `install.sh` again. `run.py benchmark` chooses render settings again after a hardware or driver change.
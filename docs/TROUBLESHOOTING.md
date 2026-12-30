# Troubleshooting

First step for almost everything: run the installer again. It repairs what is broken and keeps what is finished.

`PY` below is `~/.roblox-story-shorts/env/Scripts/python.exe` on Windows and `~/.roblox-story-shorts/env/bin/python` elsewhere. `RUN` is `~/.claude/skills/roblox-story-shorts/run.py`.

| Message or problem | What to do |
|---|---|
| `FFmpeg could not be installed` | Install it by hand (`winget install Gyan.FFmpeg`, `brew install ffmpeg`, `sudo apt-get install ffmpeg`), then run the installer again |
| `the graphics test did not run`, `no OpenGL 3.3` | Update the graphics driver. Linux: `sudo apt-get install -y libegl1 libgl1-mesa-dri`. Remote desktop sessions and virtual machines often have no OpenGL 3.3 |
| `WARNING: no graphics chip is used` | Rendering works on the processor and can take hours. Install the driver of your graphics chip, then `PY RUN benchmark` |
| Voice model download stops | Run the installer again; it continues where it stopped |
| Download blocked at work or school | Put `kokoro-v1.0.onnx` in a folder and run the installer with `--models FOLDER` |
| Not enough space on the system disk | Set the environment variable `RSS_DATA` to a folder on another disk permanently, then install |
| Slash command is missing | Start a new Claude Code session |
| `STORY HAS ERRORS` | Every mistake is listed with its line and shot; correct them in the story file and run the same command |
| `FAILED: pace ...` | Change `pause` values in the story |
| `FAILED: length ...` | Add or cut lines (40-179 seconds) |
| Computer slow while rendering | Normal; it uses the graphics chip fully. Close games and other video programs |
| Encoder errors after a driver update | `PY RUN benchmark` chooses again |
| Stopped in the middle | Run the same command; finished parts are reused |

Check the installation: `PY RUN doctor`. Tiny test video: `PY RUN selftest`.

## Reporting a problem
Open an issue with the last 20 lines of the output and the contents of `~/.roblox-story-shorts/config.json`. That file contains folder paths, which can include your user name: remove it first.

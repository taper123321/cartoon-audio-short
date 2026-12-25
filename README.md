# cartoon-audio-short

A skill for [Claude Code](https://claude.com/claude-code) that makes vertical 3D animated shorts. Bring a voiceover, a script, or nothing at all. Claude offers ideas, writes the script, builds the characters and places, adds sound, and renders a finished 1080x1920 MP4.

![Frames from the worked example, "The 3 A.M. Knock"](preview.jpg)

Everything is made by code on your own computer: no image or video generator, no paid service, no stock sounds. You record the voice.

## Install

In Claude Code:

```
/plugin marketplace add taper123321/cartoon-audio-short
/plugin install cartoon-audio-short@cartoon-audio-short
```

Or by hand: copy the folder `skills/cartoon-audio-short` into `~/.claude/skills/` (on Windows, `C:\Users\<you>\.claude\skills\`). The zip on the [releases page](https://github.com/taper123321/cartoon-audio-short/releases) holds just that folder.

## What you need

- Node.js 22 or newer, then `npm i -g playwright-core`
- Python 3 with `python -m pip install numpy pillow`
- ffmpeg, or `python -m pip install imageio-ffmpeg`
- Google Chrome or Microsoft Edge
- A graphics card is best. Without one, set `SOFTWARE_GL=1`; it works but is much slower.
- Optional: `python -m pip install faster-whisper` for more exact word timing

The skill needs to run programs on a computer, so use it in Claude Code rather than in a plain chat.

## Use

Ask Claude something like:

- "Make me an animated short, give me ideas"
- "Here is my voiceover and script, turn it into a cartoon short"

Claude shows you a sheet of still frames before the long render. A 30-second film is 900 frames, at roughly 0.5 to 1 second each on a laptop graphics chip.

## Good to know

- The default look is moody and semi-realistic, with modern Slavic characters. Ask for something else and Claude will change it.
- Claude cannot hear the result, so listen to the sound yourself.
- To use your own sound recordings, put them in the project's `sounds/` folder under the name of the sound they replace.

## Licence

MIT, see [LICENSE](LICENSE). Includes [three.js](https://threejs.org), also MIT; its licence is in `skills/cartoon-audio-short/kit/web/vendor/three-LICENSE`.

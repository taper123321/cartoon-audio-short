# cartoon-audio-short

Two skills for [Claude Code](https://claude.com/claude-code) that make vertical 1080x1920 animated videos.

| Skill | You bring | You get |
|---|---|---|
| `story-to-tiktok` | A pasted transcript or story, any topic | A series of 60-90 second 2D parts with hooks, hard cliffhangers, a different voice for each character, captions, natural ambience, an end card, covers and descriptions |
| `cartoon-audio-short` | A voiceover, a script, or nothing at all | One 3D animated short: ideas, script, characters, places, sound and the finished film |

## story-to-tiktok

![Frames from the worked example, "The Keys"](preview-story.jpg)

Paste a transcript and Claude does the rest: it rewrites the story in its own words, splits it into parts, voices it, draws it, and renders the files. Say what you want changed afterwards.

The voices come from your own recording or from a model on your computer. It was tested with [Fish Audio Drama 3](https://huggingface.co/fishaudio/drama-3) (about 20 GB, 16 GB graphics card) through a llama.cpp development build whose server has a `/tts` route. Any local server that takes text and returns a WAV can be connected. The model is not included; its licence asks for a "Built with Fish Audio" line in the video description.

If the story belongs to someone else, get permission or credit the author.

**Sponsor banner (optional).** Send the banner file together with the sponsor's rules, and Claude places it in every part the way those rules say: times, size, position, sound, background removal. Every sponsor is different, so you bring both each time. If you do not mention a banner, nothing is added.

## cartoon-audio-short

![Frames from the worked example, "The 3 A.M. Knock"](preview.jpg)

Everything is made by code on your own computer: no image or video generator, no paid service, no stock sounds. For the 3D shorts you record the voice.

## Install

In Claude Code:

```
/plugin marketplace add taper123321/cartoon-audio-short
/plugin install cartoon-audio-short@cartoon-audio-short
```

Or by hand: copy the folders inside `skills/` into `~/.claude/skills/` (on Windows, `C:\Users\<you>\.claude\skills\`). The zip on the [releases page](https://github.com/taper123321/cartoon-audio-short/releases) is version 1.0.0 and holds only `cartoon-audio-short`.

## What you need

- Node.js 22 or newer, then `npm i -g playwright-core`
- Python 3 with `python -m pip install numpy pillow`
- ffmpeg, or `python -m pip install imageio-ffmpeg`
- Google Chrome or Microsoft Edge
- A graphics card is best. Without one, set `SOFTWARE_GL=1`; it works but is much slower.
- `python -m pip install faster-whisper`: needed for `story-to-tiktok`, optional for `cartoon-audio-short` (more exact word timing)

The skill needs to run programs on a computer, so use it in Claude Code rather than in a plain chat.

## Use

Ask Claude something like:

- "Make me an animated short, give me ideas"
- "Here is my voiceover and script, turn it into a cartoon short"
- Or paste a transcript: "make a TikTok series from this"

Claude shows you a sheet of still frames before the long render. A 30-second 3D film is 900 frames, at roughly 0.5 to 1 second each on a laptop graphics chip. The 2D parts are much faster: a few minutes each.

## Good to know

- `story-to-tiktok` also draws new characters and places for each story.
- The default 3D look is moody and semi-realistic, with modern Slavic characters. Ask for something else and Claude will change it.
- Claude cannot hear the result, so listen to the sound yourself.
- To use your own sound recordings, put them in the project's `sounds/` folder under the name of the sound they replace.

## Licence

MIT, see [LICENSE](LICENSE). Includes [three.js](https://threejs.org), also MIT; its licence is in `skills/cartoon-audio-short/kit/web/vendor/three-LICENSE`.

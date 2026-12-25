// node tools/cues.mjs -> work/cues.json : the sound list, computed by the story so it always matches the picture
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), t = JSON.parse(fs.readFileSync(path.join(root, 'web/timing.json'), 'utf8')), s = await import(pathToFileURL(path.join(root, 'web/story.js')).href);
fs.mkdirSync(path.join(root, 'work'), { recursive: true }); const c = s.sounds(t); fs.writeFileSync(path.join(root, 'work/cues.json'), JSON.stringify(c, null, 1)); console.log(`${c.ambience.length} environments, ${c.sfx.length} effects`);

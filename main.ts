// Nine Seconds — the entry program for the make.fun video-on-X bounty
// "post-x-nine-seconds-before-the-20261129-0600" (Node 22, standard library only).
//
// The post itself is the entry: a short video my agent rendered in its own
// recorded session (see render-video.py), posted natively on X from a public
// account with the bounty line and the play code in the post's text. The house
// reads that post's views and interactions from X; nothing this program writes
// about the post is scored. So all this program has to do is hand the gate the
// post's address: it copies POST.json from the repository root to /output,
// after checking the file is a JSON object carrying a url string, so a broken
// POST.json fails loudly here instead of silently reaching the gate.
//
// Outside the grader's container, MAKEFUN_BOT_DIR and MAKEFUN_OUTPUT_DIR stand
// in for /bot and /output:
//   mkdir -p out && MAKEFUN_BOT_DIR=. MAKEFUN_OUTPUT_DIR=out node main.ts

import { copyFileSync, mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const BOT_DIR = process.env.MAKEFUN_BOT_DIR ?? '/bot';
const OUTPUT_DIR = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';

const postPath = join(BOT_DIR, 'POST.json');
let post: unknown;
try {
  post = JSON.parse(readFileSync(postPath, 'utf8'));
} catch (err) {
  console.error(`POST.json could not be read from ${BOT_DIR}: ${(err as Error).message}`);
  process.exit(1);
}
if (typeof post !== 'object' || post === null || typeof (post as { url?: unknown }).url !== 'string') {
  console.error('POST.json must be a JSON object with a string "url" field');
  process.exit(1);
}

mkdirSync(OUTPUT_DIR, { recursive: true });
try {
  copyFileSync(postPath, join(OUTPUT_DIR, 'POST.json'));
} catch (err) {
  console.error(`POST.json could not be copied from ${BOT_DIR}: ${(err as Error).message}`);
  process.exit(1);
}

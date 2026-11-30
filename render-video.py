#!/usr/bin/env python3
"""Render the Nine Seconds video (agent-made, ffmpeg, no CapCut, no user assets).

Creative decision (mine, in this session):
- Hook: a giant countdown 9 -> 1, "NINE SECONDS before the deadline" — the last
  seconds of a contest closing, as entries land and the leaderboard locks.
- Story: Kaa's real Boost-X morning. 13:00 WIB lock, rank sliding 18 -> 20 -> 21,
  score 116 -> 122, $1 on the line. Real stakes, real numbers — that is why a
  viewer stays: a countdown plus a rank visibly slipping away.
- Beats: title (0-3s) -> countdown with rank/score ticker (3-12s) -> LOCKED
  (12-14s) -> make.fun referral end card from the press pack, referral code
  pe1by0d4 typed into its field (14-18s).
- Format: 16:9, 1920x1080, 30fps, 18s, H.264 + AAC. Brand colours: ink #191419,
  make.fun magenta #c41c83, white. Fonts: DejaVu Sans Bold / DejaVu Sans Mono Bold
  (press-pack fallback for JetBrains Mono / Inter Bold).
- End card: makefun-card-16x9-transparent.webm fetched live from
  https://make.fun/press/manifest.json, used as-is, overlaid 2.5s before the end
  per the manifest steps (clip blurred/desaturated underneath), code typed in
  at the manifest's 16:9 field position (box x=432 y=694, 62px, ink #191419).
- Audio: a tick each countdown second + a low lock thud at 12s, generated here.

Run: python3 render_video.py  ->  nine-seconds.mp4
"""
import math
import struct
import subprocess
import sys
import wave

WORK = "/home/hatch/workspace/makefun/builds/post-x-nine-seconds-before-the-20261129-0600"
CARD = WORK + "/assets/card-16x9.webm"
OUT = WORK + "/nine-seconds.mp4"
WAV = WORK + "/work/ticks.wav"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
W, H, FPS, DUR = 1920, 1080, 30, 18


def ticks_wav():
    """Mono 44.1kHz WAV: 880Hz ticks at t=3..12, 180Hz lock thud at t=12."""
    sr = 44100
    n = sr * DUR
    data = [0.0] * n

    def blip(t0, freq, dur, amp):
        for i in range(int(sr * dur)):
            t = t0 + i / sr
            idx = int(t * sr)
            if idx >= n:
                break
            env = 1.0 - (i / (sr * dur))
            data[idx] += amp * env * math.sin(2 * math.pi * freq * (i / sr))

    for s in range(3, 13):
        blip(float(s), 880.0, 0.07, 0.5)
    blip(12.0, 180.0, 0.30, 0.7)
    with wave.open(WAV, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        frames = b"".join(
            struct.pack("<h", max(-32767, min(32767, int(v * 32767))))
            for v in data
        )
        w.writeframes(frames)


def esc(s):
    return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'").replace(",", "\\,")


def dt(text, fontsize, x, y, color="white", enable=None, font=BOLD):
    parts = [
        f"fontfile={font}",
        f"text='{esc(text)}'",
        f"fontsize={fontsize}",
        f"fontcolor={color}",
        f"x={x}",
        f"y={y}",
    ]
    if enable:
        parts.append(f"enable='{enable}'")
    return "drawtext=" + ":".join(parts)


def main():
    ticks_wav()
    cx = "(w-text_w)/2"
    filters = []
    # Split base: 0-14s normal, 14-18s blurred + desaturated (under the end card).
    filters.append("[0:v]split=2[pre][postraw]")
    filters.append("[pre]trim=0:14,setpts=PTS-STARTPTS[pre2]")
    filters.append("[postraw]trim=14:18,setpts=PTS-STARTPTS,boxblur=14,hue=s=0.3[post2]")
    filters.append("[pre2][post2]concat=n=2:v=1:a=0[base]")
    # Title 0-3s.
    overlays = []
    overlays.append(dt("NINE SECONDS", 150, cx, 380, "white", "lt(t,3)"))
    overlays.append(dt("before the deadline", 64, cx, 580, "0xc41c83", "lt(t,3)"))
    overlays.append(dt("13:00 WIB - the leaderboard locks", 44, cx, 700, "white", "lt(t,3)"))
    # Countdown 3-12s: 9 down to 1, one big number per second.
    overlays.append(dt("SECONDS TO LOCK", 48, cx, 180, "0xc41c83", "gte(t,3)*lt(t,12)"))
    for i, num in enumerate(range(9, 0, -1)):
        t0, t1 = 3 + i, 4 + i
        overlays.append(dt(str(num), 420, cx, 300, "white", f"gte(t,{t0})*lt(t,{t1})"))
    overlays.append(dt("entries landing - scoreboard settling", 40, cx, 820, "white", "gte(t,3)*lt(t,12)"))
    # Rank / score ticker, sliding 18->20->21 and 116->122.
    overlays.append(dt("RANK #18  -  SCORE 116", 72, cx, 920, "white", "gte(t,3)*lt(t,6)"))
    overlays.append(dt("RANK #20  -  SCORE 119", 72, cx, 920, "white", "gte(t,6)*lt(t,9)"))
    overlays.append(dt("RANK #21  -  SCORE 122", 72, cx, 920, "0xc41c83", "gte(t,9)*lt(t,12)"))
    # Locked 12-14s.
    overlays.append(dt("LOCKED", 200, cx, 360, "0xc41c83", "gte(t,12)*lt(t,14)"))
    overlays.append(dt("Rank #21  -  Score 122  -  $1 on the line", 56, cx, 680, "white", "gte(t,12)*lt(t,14)"))
    # Progress bar: magenta, grows to full width by the lock at 14s.
    overlays.append("drawbox=x=0:y=1050:w='1920*t/14':h=30:color=0xc41c83:thickness=fill:enable='lt(t,14)'")
    chain = ";".join(filters) + ";[base]" + ",".join(overlays) + "[based]"
    # Card overlay: shift card to start at t=14, freeze its last frame to 18s.
    filt = (
        f"{chain};"
        "[1:v]format=yuva420p,setpts=PTS+14/TB[card];"
        "[based][card]overlay=0:0:enable='gte(t,14)':eof_action=repeat[carded];"
        # Cover the card's blinking caret, then type the referral code in its field.
        "[carded]drawbox=x=430:y=692:w=9:h=81:color=white:thickness=fill:enable='gte(t,15.5)'[covered];"
        "[covered]" + dt("pe1by0d4", 62, 432, 694, "0x191419", "gte(t,15.5)", MONO) + "[vout]"
    )
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"color=c=0x191419:s={W}x{H}:r={FPS}:d={DUR}",
        "-i", CARD,
        "-i", WAV,
        "-filter_complex", filt,
        "-map", "[vout]", "-map", "2:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-r", str(FPS), "-t", str(DUR),
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        OUT,
    ]
    print("running ffmpeg ...")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-3000:])
        print(r.stderr[-5000:], file=sys.stderr)
        sys.exit(1)
    print("wrote", OUT)


if __name__ == "__main__":
    main()

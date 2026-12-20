#!/usr/bin/env python3
"""Make the Hindi voiceover and timing for a script.

usage: voice.py <script.json> <outdir> [--dry]
writes <outdir>/voice.mp3 and <outdir>/timing.json
  timing.json = {"duration": s, "scenes": [{"start","end"}], "words": [{"text","start","end"}]}
--dry : no API call; estimates timing at the brand's pace (for layout previews only).
The ElevenLabs key is injected by the network proxy; set ELEVENLABS_API_KEY only if you run this elsewhere.
"""
import base64, json, os, subprocess, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
TAIL = 1.2  # seconds of hold after the last word, so the end card can breathe


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def words_from_chars(chars, starts, ends):
    words, cur, ws, we = [], "", None, None
    for c, s, e in zip(chars, starts, ends):
        if c.isspace():
            if cur:
                words.append({"text": cur, "start": ws, "end": we})
            cur, ws = "", None
            continue
        if ws is None:
            ws = s
        cur += c
        we = e
    if cur:
        words.append({"text": cur, "start": ws, "end": we})
    return words


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry" in sys.argv
    script, out = load(args[0]), Path(args[1])
    out.mkdir(parents=True, exist_ok=True)
    brand = load(HERE / "brand" / "brand.json")
    v = brand["voice"]

    texts = [s["say"].strip() for s in script["scenes"]]
    full, offsets = "", []
    for t in texts:
        offsets.append(len(full))
        full += t + " "
    full = full.strip()

    if dry:
        wps = brand["pace"]["words_per_second_max"] * 0.9
        chars, starts, ends, t = [], [], [], 0.3
        for w in full.split(" "):
            d = max(0.18, len(w) / 6 / wps * 1.6)
            for i, c in enumerate(w):
                chars.append(c); starts.append(t + d * i / len(w)); ends.append(t + d * (i + 1) / len(w))
            t += d
            chars.append(" "); starts.append(t); ends.append(t)
            if w.endswith(("।", ".", "?", "!")):
                t += 0.35
        audio_len = t
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                        "-t", f"{audio_len + TAIL:.2f}", str(out / "voice.mp3")], check=True)
    else:
        payload = {
            "text": full,
            "model_id": v["model_id"],
            "voice_settings": {k: v[k] for k in ("stability", "similarity_boost", "style", "speed") if k in v},
        }
        if v.get("language_code"):
            payload["language_code"] = v["language_code"]  # forces Hindi pronunciation of Devanagari words
        body = json.dumps(payload).encode()
        req = urllib.request.Request(
            f"https://api.elevenlabs.io/v1/text-to-speech/{v['voice_id']}/with-timestamps?output_format=mp3_44100_128",
            data=body, method="POST",
            headers={"Content-Type": "application/json", "xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "proxy-injected")})
        with urllib.request.urlopen(req, timeout=300) as r:
            res = json.load(r)
        raw = out / "voice_raw.mp3"
        raw.write_bytes(base64.b64decode(res["audio_base64"]))
        al = res.get("normalized_alignment") or res["alignment"]
        if "".join(al["characters"]) != full:  # fall back to raw alignment if normalised text differs
            al = res["alignment"]
        tempo = float(v.get("tempo", 1.0))
        chars = al["characters"]
        starts = [x / tempo for x in al["character_start_times_seconds"]]
        ends = [x / tempo for x in al["character_end_times_seconds"]]
        audio_len = ends[-1]
        # tempo (pitch kept), loudness to reel standard (-14 LUFS), then the tail
        af = (f"atempo={tempo}," if abs(tempo - 1) > 1e-3 else "") + f"loudnorm=I=-14:TP=-1.5:LRA=11,apad=pad_dur={TAIL}"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw), "-af", af, "-ar", "44100",
                        "-t", f"{audio_len + TAIL:.3f}", str(out / "voice.mp3")], check=True)

    # scene boundaries from the first character of each scene's text
    def t_at(ci):
        ci = min(ci, len(starts) - 1)
        while ci < len(chars) - 1 and chars[ci].isspace():
            ci += 1
        return starts[ci]

    sc_starts = [0.0] + [max(0.0, t_at(o) - 0.12) for o in offsets[1:]]
    total = audio_len + TAIL
    scenes = [{"start": round(s, 3), "end": round(sc_starts[i + 1] if i + 1 < len(sc_starts) else total, 3)}
              for i, s in enumerate(sc_starts)]
    words = [{"text": w["text"], "start": round(w["start"], 3), "end": round(w["end"], 3)}
             for w in words_from_chars(chars, starts, ends)]
    timing = {"duration": round(total, 3), "scenes": scenes, "words": words}
    (out / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=1), encoding="utf-8")
    wps = len(words) / max(audio_len, 0.1)
    print(f"voice: {total:.1f}s, {len(words)} words, {wps:.2f} words/s, {len(scenes)} scenes")
    lo, hi = script.get("target_seconds") or brand["pace"]["target_seconds"]
    if not lo <= total <= hi + 5:
        print(f"WARN: length {total:.1f}s is outside {lo}-{hi}s: trim or add to the script")
    if wps > brand["pace"]["words_per_second_max"]:
        print("WARN: too fast for this audience: cut words, don't speed up")


if __name__ == "__main__":
    main()

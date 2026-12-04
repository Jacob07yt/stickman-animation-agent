"""Studio-quality narration with Chatterbox TTS (MIT licence), checked word by word.

Each scene is generated one sentence at a time in the channel narrator's voice (a short reference clip). Every take
is transcribed with Whisper and compared with the script; a take with any wrong, missing or extra word, or a
suspicious length (garbled or trailing noise), is regenerated with a new seed. Takes are trimmed, joined with
punctuation-aware pauses and run through a light voice polish (high-pass, EQ, de-esser, gentle compression).
Loudness is normalised later for the whole video by render_project.sh.

Usage (run with the TTS venv made by src/pipeline/setup.sh):
  .venv-tts/bin/python scripts/chatterbox_tts.py --script scripts/narration-script.json --output audio
      [--ref ../../assets/voices/narrator.wav] [--scenes 01,02] [--strict]
Writes audio/scene-NN.wav (24 kHz mono, same layout as kokoro_tts.py) and audio/voice-report.json.
Exit code 2 if any sentence still had word errors after all retries (the report lists them).
"""
import argparse, difflib, json, re, subprocess, sys, tempfile, time
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from kokoro_tts import prepare, normalize_numbers, two_digits, ONES  # same text normalisation as the Kokoro path

SR = 24000
POLISH = ("highpass=f=70,equalizer=f=200:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1.2:g=2.5,"
          "deesser=i=0.4,acompressor=threshold=-20dB:ratio=2.5:attack=5:release=80:makeup=2")


def load_pron():
    """channel/pronunciations.json: {"Ousamequin": "Oo-sah-meh-kwin"} - spelling sent to the voice only."""
    p = ROOT / "channel" / "pronunciations.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


TURN = r"(But|Except|And then|So|Then|Yet|Instead)\b"


def sentences(text, limit=200):
    """Chunks of whole sentences up to `limit` characters (fewer, longer takes are faster and flow better).
    A chunk always ends at "..." and before a turn word ("But", "Except", ...) so those beats get a real pause."""
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", text) if p.strip()]
    out = []
    for p in parts:
        short_beat = out and out[-1].endswith("...") and len(out[-1]) < 20  # "Except..." stays with its line
        if out and (short_beat or (not out[-1].endswith("...") and not re.match(TURN, p))) and len(out[-1]) + len(p) < limit:
            out[-1] = out[-1] + " " + p
        else:
            out.append(p)
    return out


def cardinal(n):
    if n < 100:
        return two_digits(n)
    for size, name in ((10**9, "billion"), (10**6, "million"), (1000, "thousand"), (100, "hundred")):
        if n >= size:
            hi, lo = divmod(n, size)
            return cardinal(hi) + " " + name + ("" if lo == 0 else (" and " if lo < 100 else " ") + cardinal(lo))


def words(s):
    s = normalize_numbers(s)
    s = re.sub(r"(?<=[A-Za-z])-?(?=\d)|(?<=\d)-?(?=[A-Za-z])", " ", s)  # U2 / U-2 / B-59 -> U 2, B 59
    s = re.sub(r"(\d)%", r"\1 percent", s)
    s = re.sub(r"\b\d{1,3}(?:,\d{3})+\b|\b\d+\b", lambda m: cardinal(int(m.group(0).replace(",", ""))), s)
    s = re.sub(r"\band\b", " ", s, flags=re.I)  # "one hundred and five" vs "one hundred five"
    s = s.replace("-", " ").replace("’", "'").lower()
    s = re.sub(r"\b(\w+)'s\b", r"\1s", s)
    return re.sub(r"[^a-z0-9' ]", " ", s).split()


def word_errors(want, heard):
    a, b = words(want), words(heard)
    errs = [(" ".join(a[i1:i2]), " ".join(b[j1:j2]))
            for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op != "equal"]
    # Whisper spelling variants that are the same spoken word are not errors
    def same(x, y):
        x, y = x.replace(" ", "").replace("'", ""), y.replace(" ", "").replace("'", "")
        # a name spelled differently by Whisper (Arkhipov / Archipov) is the same spoken word
        return x == y or (x[:1] == y[:1] and len(x) >= 5 and difflib.SequenceMatcher(None, x, y).ratio() >= 0.8)
    return [e for e in errs if not same(*e)]


def trim(w, thresh_db=-42, pad=0.04):
    env = np.abs(w)
    k = int(0.01 * SR)
    if len(env) > k:
        env = np.convolve(env, np.ones(k) / k, mode="same")
    loud = np.where(env > 10 ** (thresh_db / 20))[0]
    if not len(loud):
        return w
    a, b = max(0, loud[0] - int(pad * SR)), min(len(w), loud[-1] + int(pad * SR))
    return w[a:b]


def gap_after(s, nxt):
    g = 0.42 if s.rstrip().endswith(("?", "!")) else 0.36
    if s.rstrip().endswith("..."):
        g = 0.55
    if nxt and re.match(TURN, nxt):
        g += 0.15  # a beat before a turn in the story
    return g


def polish(w):
    with tempfile.TemporaryDirectory() as d:
        a, b = Path(d) / "in.wav", Path(d) / "out.wav"
        sf.write(a, w, SR, subtype="FLOAT")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(a), "-af", POLISH, "-ar", str(SR), "-ac", "1",
                        "-c:a", "pcm_f32le", str(b)], check=True)
        out, _ = sf.read(b, dtype="float32")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--ref", default="", help="narrator reference clip (default: config.voiceRef, else assets/voices/narrator.wav)")
    ap.add_argument("--exaggeration", type=float, default=0)
    ap.add_argument("--cfg", type=float, default=0)
    ap.add_argument("--scenes", default="")
    ap.add_argument("--tail", type=float, default=0.25)
    ap.add_argument("--tries", type=int, default=5)
    ap.add_argument("--whisper", default="base.en", help="fast first check; failures are re-checked with small.en")
    ap.add_argument("--strict", action="store_true", help="exit 2 if any sentence keeps a word error")
    ap.add_argument("--rescore", action="store_true", help="re-check voice-report.json with the current matcher (no audio)")
    a = ap.parse_args()
    if a.rescore:
        rpath = Path(a.output) / "voice-report.json"
        rep = json.loads(rpath.read_text())
        for log in rep.values():
            for x in log:
                x["errors"] = word_errors(x["text"], x["heard"])
        rpath.write_text(json.dumps(rep, indent=1), encoding="utf-8")
        left = [(sid, x["errors"]) for sid, log in rep.items() for x in log if x["errors"] or x["odd_length"]]
        print(f"rescored: {len(left)} flagged", *left, sep="\n  ")
        sys.exit(2 if left and a.strict else 0)

    proj = Path(a.script).resolve().parent.parent
    cfg = {}
    if (proj / "video-project.json").exists():
        cfg = json.loads((proj / "video-project.json").read_text(encoding="utf-8")).get("config", {})
    ref = Path(a.ref or cfg.get("voiceRef") or ROOT / "assets" / "voices" / "narrator.wav")
    if not ref.is_absolute() and not ref.exists():
        ref = ROOT / ref
    exag = a.exaggeration or float(cfg.get("voiceExaggeration") or 0.4)
    cfgw = a.cfg or float(cfg.get("voiceCfg") or 0.5)
    print(f"chatterbox ref={ref} exaggeration={exag} cfg={cfgw}", flush=True)

    import torch
    from chatterbox.tts import ChatterboxTTS
    from faster_whisper import WhisperModel
    torch.set_num_threads(max(1, (torch.get_num_threads() or 4)))
    model = ChatterboxTTS.from_pretrained(device="cpu")
    model.prepare_conditionals(str(ref), exaggeration=exag)
    asr = WhisperModel(a.whisper, device="cpu", compute_type="int8")
    asr2 = []  # small.en, loaded only when the fast check disagrees
    pron = load_pron()

    def say(text, seed):
        spoken = text
        for k, v in pron.items():
            spoken = re.sub(rf"\b{re.escape(k)}\b", v, spoken)
        torch.manual_seed(seed)
        w = model.generate(spoken, exaggeration=exag, cfg_weight=cfgw).squeeze(0).cpu().numpy().astype(np.float32)
        return trim(w)

    def hear(w, m=None):
        x = w[np.linspace(0, len(w) - 1, int(len(w) * 16000 / SR)).astype(int)] if len(w) else w
        segs, _ = (m or asr).transcribe(x, language="en", beam_size=5, condition_on_previous_text=False)
        return " ".join(s.text.strip() for s in segs)

    def check(text, w):
        heard = hear(w); errs = word_errors(text, heard)
        if errs:  # a second, more accurate listener before calling it a bad take
            if not asr2:
                asr2.append(WhisperModel("small.en", device="cpu", compute_type="int8"))
            h2 = hear(w, asr2[0]); e2 = word_errors(text, h2)
            if len(e2) < len(errs):
                heard, errs = h2, e2
        return heard, errs

    script = json.loads(Path(a.script).read_text(encoding="utf-8"))
    out = Path(a.output); out.mkdir(parents=True, exist_ok=True)
    only = {s.strip() for s in a.scenes.split(",") if s.strip()}
    rpath = out / "voice-report.json"
    report = json.loads(rpath.read_text()) if rpath.exists() and only else {}
    bad = 0
    for scene in script["scenes"]:
        sid = str(scene["id"]).zfill(2)
        if only and sid not in only:
            continue
        t0 = time.time()
        sents = sentences(prepare(scene["narration"]))
        pieces, log = [], []
        for i, s in enumerate(sents):
            best = None
            for k in range(a.tries):
                w = say(s, 1000 * int(sid) + 10 * i + k)
                heard, errs = check(s, w)
                rate = len(w) / SR / max(1, len(s))  # seconds per character
                odd = not (0.035 <= rate <= 0.11)
                score = len(errs) + (3 if odd else 0)
                if best is None or score < best[0]:
                    best = (score, w, heard, errs, odd, k + 1)
                if score == 0:
                    break
            score, w, heard, errs, odd, takes = best
            if score:
                bad += 1
                print(f"  scene-{sid} sentence {i+1}: still {errs}{' (odd length)' if odd else ''} after {takes} takes", flush=True)
            log.append({"text": s, "heard": heard, "takes": takes, "errors": errs, "odd_length": odd})
            pieces += [w, np.zeros(int(SR * gap_after(s, sents[i + 1] if i + 1 < len(sents) else "")), np.float32)]
        audio = polish(np.concatenate(pieces[:-1] or [np.zeros(1, np.float32)]))
        peak = float(np.max(np.abs(audio))) or 1.0
        if peak > 0.98:
            audio = audio * (0.98 / peak)
        audio = np.concatenate([audio, np.zeros(int(a.tail * SR), np.float32)])
        sf.write(out / f"scene-{sid}.wav", audio, SR, subtype="PCM_16")
        report[sid] = log
        print(f"scene-{sid}.wav  {len(audio)/SR:.2f}s  {sum(x['takes'] for x in log)} takes for {len(log)} sentences  "
              f"({time.time()-t0:.0f}s)", flush=True)
    rpath.write_text(json.dumps(report, indent=1), encoding="utf-8")
    if bad:
        print(f"WARNING: {bad} sentence(s) kept word errors - see {rpath}", flush=True)
        if a.strict:
            sys.exit(2)


if __name__ == "__main__":
    main()

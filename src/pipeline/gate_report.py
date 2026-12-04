"""Quality-gate evidence for a finished video (PLAYBOOK.md section 3).

Works on the rendered file, not the plan:
  - contact sheet with one frame from the middle of every scene      -> gate/frames.png
  - Whisper transcript of the final audio vs the script, word diffs  -> gate/transcript-diff.txt
  - integrated loudness / true peak                                   -> gate/report.json
  - format check (resolution, duration)
  - blank parchment (> 0.5 s) and frozen picture (> 4 s) spans               -> report.json "picture"
  - layout problems: overlaps, half-hidden labels, cut-off objects          -> gate/layout.json
  - voice takes that kept a word error (Chatterbox voice-report.json)      -> report.json "voice"
  - "flawless": all of the above clean (required for long videos)

Usage: .venv/bin/python src/pipeline/gate_report.py projects/<slug> [--vertical]
"""
import argparse, difflib, json, os, re, subprocess, sys
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--vertical", action="store_true")
    a = ap.parse_args()
    proj = Path(a.project).resolve(); slug = proj.name
    video = proj / "output" / f"{slug}.mp4"; gate = proj / "gate"; gate.mkdir(exist_ok=True)
    report = {"video": str(video)}

    # Format
    p = sh(["ffprobe", "-v", "error", "-show_entries", "stream=width,height:format=duration", "-of", "json", str(video)])
    info = json.loads(p.stdout)
    vs = [s for s in info["streams"] if "width" in s][0]
    want = (1080, 1920) if a.vertical else (1920, 1080)
    report["format"] = {"width": vs["width"], "height": vs["height"], "duration": float(info["format"]["duration"]),
                        "ok": (vs["width"], vs["height"]) == want}

    # Loudness
    p = sh(["ffmpeg", "-hide_banner", "-i", str(video), "-af", "ebur128=peak=true", "-f", "null", "-"])
    summ = p.stderr[p.stderr.rfind("Summary"):]
    I = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summ).group(1))
    peak = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", summ).group(1))
    report["loudness"] = {"integrated_lufs": I, "true_peak_dbfs": peak, "ok": -15.5 <= I <= -12.5 and peak <= -1.0}

    # One frame from the middle of every scene
    starts, t = [], 0.0
    for f in sorted((proj / "timestamps").glob("scene-*.json")):
        d = json.loads(f.read_text())["duration"]; starts.append(t + (d + 0.5) / 2); t += d + 0.5
    frames = gate / "frames"; frames.mkdir(exist_ok=True)
    for i, s in enumerate(starts, 1):
        sh(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{s:.2f}", "-i", str(video), "-frames:v", "1",
            "-vf", "scale=480:-1", str(frames / f"f{i:02d}.png")])
    cols = 6 if not a.vertical else 8
    sh(["ffmpeg", "-loglevel", "error", "-y", "-pattern_type", "glob", "-i", str(frames / "f*.png"),
        "-vf", f"tile={cols}x{-(-len(starts)//cols)}", "-frames:v", "1", str(gate / "frames.png")])
    report["frames"] = {"count": len(starts), "sheet": str(gate / "frames.png")}

    # Transcript of the final audio vs script
    from faster_whisper import WhisperModel
    import numpy as np
    wav = gate / "final.wav"
    sh(["ffmpeg", "-loglevel", "error", "-y", "-i", str(video), "-ac", "1", "-ar", "16000", str(wav)])
    import soundfile as sf
    audio, _ = sf.read(str(wav), dtype="float32")
    segs, _ = WhisperModel("small.en", device="cpu", compute_type="int8").transcribe(audio, language="en")
    heard = " ".join(s.text for s in segs)
    script = json.loads((proj / "scripts" / "narration-script.json").read_text())
    said = " ".join(s["narration"] for s in script["scenes"])
    norm = lambda x: re.sub(r"[^a-z0-9 ]", " ", x.lower()).split()
    A, B = norm(said), norm(heard)
    diffs = [f"script: {' '.join(A[i1:i2])!r:40} heard: {' '.join(B[j1:j2])!r}"
             for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B).get_opcodes() if op != "equal"]
    (gate / "transcript-diff.txt").write_text("\n".join(diffs) + "\n", encoding="utf-8")
    report["transcript"] = {"script_words": len(A), "diff_count": len(diffs), "file": str(gate / "transcript-diff.txt")}
    wav.unlink(missing_ok=True)

    # Blank parchment and frozen picture, measured on the final file (4 frames a second, small greyscale)
    report["picture"] = picture_scan(video, report["format"]["duration"], a.vertical)

    # Layout: overlaps, half-hidden labels, objects cut off at the frame edge (plays every composition)
    root = Path(__file__).resolve().parents[2]
    p = sh(["node", str(root / "src" / "render" / "layout_check.cjs"), str(proj), "0.2"])
    lay = json.loads((gate / "layout.json").read_text()) if (gate / "layout.json").exists() else None
    report["layout"] = {"problems": len(lay) if lay is not None else None, "file": str(gate / "layout.json"),
                        "error": p.stderr[-300:] if lay is None else ""}

    # Voice takes that kept a word error (written by scripts/chatterbox_tts.py)
    vr = proj / "audio" / "voice-report.json"
    if vr.exists():
        v = json.loads(vr.read_text())
        bad = [f"scene-{sid}: {x['errors']}" for sid, l in v.items() for x in l if x["errors"] or x["odd_length"]]
        report["voice"] = {"engine": "chatterbox", "sentences": sum(len(l) for l in v.values()), "flagged": bad}
    else:
        report["voice"] = {"engine": "kokoro (no per-sentence check)", "flagged": []}

    # Flawless = what the long-video rules in .claude/skills/daily-batch/SKILL.md require
    report["flawless"] = {
        "layout": report["layout"]["problems"] == 0,
        "no_blank": not report["picture"]["blank"],
        "no_long_holds": not report["picture"]["holds"],
        "voice": report["voice"]["engine"] == "chatterbox" and not report["voice"]["flagged"],
        "loudness": report["loudness"]["ok"], "format": report["format"]["ok"]}
    report["flawless"]["all"] = all(report["flawless"].values())

    (gate / "report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


def picture_scan(video, duration, vertical, fps=4, blank_s=0.5, hold_s=4.0, end_card_s=8.0):
    """Spans where the frame is empty parchment (> blank_s) or does not change at all (> hold_s).
    The last end_card_s seconds (end card) are allowed to hold."""
    import numpy as np
    w, h = (90, 160) if vertical else (160, 90)
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(video), "-vf", f"fps={fps},scale={w}:{h},format=rgb24",
                        "-f", "rawvideo", "-"], capture_output=True, check=False)
    f = np.frombuffer(p.stdout, np.uint8).reshape(-1, h, w, 3).astype(np.int16)
    # "ink" = pixels far from the frame's background colour in any channel (red text on a dark shade counts)
    ink = np.array([(np.abs(x - np.median(x.reshape(-1, 3), axis=0)).max(axis=2) > 30).mean() for x in f])
    still = np.r_[False, np.abs(np.diff(f, axis=0)).mean(axis=(1, 2, 3)) < 0.15]

    def spans(mask, min_s):
        out, start = [], None
        for i, m in enumerate(list(mask) + [False]):
            if m and start is None:
                start = i
            elif not m and start is not None:
                a, b = start / fps, i / fps
                if b - a >= min_s and a < duration - end_card_s:
                    out.append([round(a, 2), round(b, 2)])
                start = None
        return out

    return {"blank": spans(ink < 0.002, blank_s), "holds": spans(still, hold_s)}


if __name__ == "__main__":
    main()

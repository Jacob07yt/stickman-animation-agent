---
name: daily-batch
description: Produce the Quiklee batch unattended - real-crime stick-figure animation, quality first: 1 flawless long case (8-12 min, 16:9) every 3rd day and at most 1 Short a day, researched, built, quality-gated at 90/100 and delivered to the owner. Use when a scheduled run or the owner asks for the daily batch.
---

# Daily batch (Quiklee - real crime, quality first)

Runs unattended in a fresh cloud session. The owner is offline: do not ask questions, make sensible decisions and
write them down. Read `PLAYBOOK.md` first and follow it; where this file and the playbook differ, the playbook wins.

## Targets

| Item | When | Format | Length |
|---|---|---|---|
| Long case | **long days only** | 1920x1080 | 8-12 min (about 1300-1900 narration words), flawless (see below) |
| Short | at most 1 a day, **only if it meets the bar** | 1080x1920 | 35-58 s (about 100-150 words), one crime moment |

Quality over speed (PLAYBOOK.md): never shorten research, skip a gate round or leave a fix undone to hit the schedule.
On a long day the long case gets the whole run; make a Short only if time is left after the long case has passed.
A day with no Short is fine. A rushed Short is not.

**Is today a long day?** Long days are 2026-11-15 and every 3rd day after it (18, 21, 24 Nov ...). Check with
`python3 -c "import datetime as d;print((d.date.today()-d.date(2026,11,15)).days%3==0)"` (use the Europe/Dublin date).
If `channel/topics-log.md` shows the previous long day's video was not delivered, today is also a long day.

Order of work on a long day: the long case first, the Short only afterwards. Deliver each item as soon as it passes the gate, so a run
that hits a usage limit still delivers what finished. Never deliver anything that scored below 90.

**High-quality long video rules** (the long video gets the run's time and attention; it must be flawless):
- Research shortlists 5 long ideas; build only the best one.
- Voice: Chatterbox narrator with every sentence checked (step 3.2). Zero flagged sentences.
- Sample-check two scenes (the hook and the busiest map/diagram scene) with `node src/render/layout_check.cjs` and a
  look at the frames before building the rest.
- Before the full render, `node src/render/layout_check.cjs projects/<slug>` must report **0 problems**: no overlapping
  text, no label half-hidden under a card or box, no person/ship covered by text, nothing cut off at the frame edge.
  Fix the scene and re-run until it is clean. Never "fix" a finding by hiding the label for good if the viewer needs it.
- Passing the gate needs 90+ from the checker **and** `gate/report.json` `"flawless": {"all": true}` (layout 0, no
  blank parchment over 0.5 s, no frozen picture over 4 s outside the end card, no flagged voice sentence, loudness and
  format OK) **and** an empty checker fix list, "optional" items included. Every claim two-sourced or attributed aloud.
- Up to 3 gate rounds. If it is still not flawless after 3 rounds, do not upload it; record why, and the next run makes
  the long video instead.

## 0. Setup (every run)

```bash
cd <repo> && git fetch origin channel-video-ideas && git checkout channel-video-ideas && git pull --ff-only
test -x .venv/bin/python && test -f models/kokoro/voices.npz && test -d node_modules/gsap && .venv-tts/bin/python -c 'import chatterbox' 2>/dev/null || bash src/pipeline/setup.sh
```
`src/pipeline/setup.sh` installs the Python venv (kokoro-onnx, faster-whisper), the Chatterbox narrator venv `.venv-tts`
(PyTorch, a few minutes the first time), downloads the Kokoro model and runs
`npm install --ignore-scripts`. Chromium/Playwright and ffmpeg are preinstalled.

Read `channel/topics-log.md`. Never repeat a topic or angle listed there.

## 1. Research (role: researcher - one Agent)

Spawn one general-purpose agent with WebSearch. Ask it to return, as JSON plus notes:
- 5 long-case ideas (long days only) and 4 Short ideas in the Quiklee niche: real crime - heists, cons and frauds,
  prison escapes, gangsters, spy cases, cold cases, famous trials, the mistake that got them caught. Start from
  `ideas/crime-case-ideas.md`, exclude everything in `channel/topics-log.md`, and drop anything the playbook's
  "Crime rules" forbid (victims who were children, sexual crimes, no public court outcome for a recent case).
- For each: the playbook score out of 100 (searchable case name / a story with a twist or a mistake / is a big channel
  already doing this angle / can we draw it well without gore / is it fresh, e.g. an anniversary or new release), with
  a one-line reason per factor.
- For the top ideas: top YouTube videos found in search (title, channel, views, date, length), and the angle nobody has used.
- For the chosen ideas: a fact sheet where **every fact has two independent sources (URLs)** - court records, official
  reports, the FBI Vault, newspapers of record, books by named authors. Facts with one source are marked
  "single-source: cut or label as claimed/reportedly". Record each named person's exact legal status
  (convicted / charged / acquitted / suspected / never charged) and whether they are alive.

Pick the highest-scoring Short idea and, on long days, the highest-scoring long idea, each **at or above 90**. If none
reaches 90, make nothing for that slot and say so in the delivery note.

## 2. Script (role: writer - one Agent per video)

Give the writer the fact sheet, `PLAYBOOK.md`, and `examples/cuban-missile-crisis/scripts/narration-script.json` as the
format reference. The script must:
- Long cases follow the Quiklee structure: **cold open** (10-20 s at the moment of the crime or the discovery) ->
  the promise ("how they pulled it off - and the one mistake that caught them") -> who and where -> the plan -> the
  crime -> the investigation -> the twist or mistake -> the outcome (trial, sentence, what happened after) ->
  a comment question and the subscribe line. Shorts: a one-line hook, three beats, a twist, "the full case is on Quiklee".
- Start with voice on the first frame (no intro, no logo). Obey the playbook's crime rules: exact legal status,
  no gore, victims treated with respect, no how-to detail.
- Use only two-source facts; anything else is cut or labelled ("reportedly", "according to accounts...").
- Plan 2-4 shot changes per sentence in each scene's `actions` (the picture changes whenever the idea changes).
- End long videos with an answerable comment question ("Would you have caught him?", "Which mistake was worse?") and
  the spoken line "I'm Stick, this is Quiklee - subscribe for the next case." End on `kit.end_card()`.
- Write years and numbers as digits (the TTS normaliser handles them); avoid ALL CAPS except emphasis words.
- Save `scripts/narration-script.json` and `sources.md` (claim -> two URLs) in the project.

## 3. Build (role: editor - main session)

Project folder: `projects/<slug>/` (gitignored). For each video:
1. `video-project.json`, `characters/*.json` (reuse `examples/cuban-missile-crisis/characters` style).
2. Voice (the channel narrator, long videos and Shorts):
   `../../.venv-tts/bin/python ../../scripts/chatterbox_tts.py --script scripts/narration-script.json --output audio --strict`
   (run inside the project folder). It speaks each sentence in the narrator voice (`assets/voices/narrator.wav`),
   transcribes every take and redoes any take with a wrong, missing or extra word, then writes `audio/voice-report.json`.
   About 6-8 s of computer time per second of speech: a 7-min video takes about an hour, so start it early and build
   scenes meanwhile with Kokoro timings only if needed. Exit code 2 = a sentence is still wrong: reword that sentence
   in the script (simpler words, spell names as they sound in `channel/pronunciations.json`) and rerun with `--scenes`.
   If a flag is only a spelling difference (U2/U-2, a name spelled another way), improve `word_errors` and run
   `--rescore` to re-check the saved transcripts without regenerating audio.
   Fallback only if Chatterbox cannot be installed: Kokoro `bm_fable` (then the video cannot count as flawless).
3. Timestamps: `.venv/bin/python scripts/whisper_transcribe.py --audio-dir audio --output timestamps`
4. Compare the transcript with the script (names, numbers); fix wording that is misread and regenerate that scene.
   Listen-check: every scene's `voice-report.json` entries have no errors and no odd_length.
5. Write `scenes.py` with the sketch kit (`src/sketch/kit.py`), modelled on `examples/cuban-missile-crisis/scenes.py`:
   every cue keyed to a word time via `Words`; brand per the playbook (ink characters, Caveat, case-board accents);
   people are rigged characters from `src/sketch/rig.py` (walk, talk, gesture, react - never static cut-outs);
   change the picture every 1.5-4 s; big text readable on a phone (min 44 px on 1080 wide, 56 px on Shorts).
   Shorts: `page(..., width=1080, height=1920)` and layouts designed for vertical.
6. **Sample check first**: build scene 01, render it with `node src/render/capture.cjs`, inspect frames, fix, then build all.
7. Snapshot every scene at 6 points (seek the timeline in Playwright) and fix layout problems before the full render.
8. Render: `bash src/pipeline/render_project.sh projects/<slug>` (frame-accurate, narration, -14 LUFS, subtitles).
9. Long videos: thumbnail (one clear idea, 1280x720, see `examples/cuban-missile-crisis/thumbnail.py`, then
   `node src/render/screenshot.cjs output/thumbnail.html output/thumbnail.jpg`) and `output/metadata.txt`
   (3 title options, description with chapters, tags, category Education, sources note). Titles and thumbnails follow
   the crime rules (no gore, no graphic words); one clear idea, e.g. the suspect and the mistake. Shorts: title + description.
No background music unless the owner adds it later.

## 4. Quality gate (role: quality checker - one Agent per video, on the finished file)

Run `.venv/bin/python src/pipeline/gate_report.py projects/<slug>` (add `--vertical` for Shorts). It also runs the layout
checker, the blank/frozen-picture scan and the voice report, and sets `"flawless"`. Then spawn the checker
agent with: the report, `gate/frames.png`, `gate/transcript-diff.txt`, the script, `sources.md` and the playbook
checklist. It must view the frame sheet, verify each item and return a score out of 100 with evidence and a fix list.
- 90 or more: pass.
- Below 90: apply the fixes and re-gate (at most 2 rounds for Shorts, 3 for long videos). Still below 90: do not deliver; record why.
- The checker also signs off the crime rules one by one (sources, legal status, no gore, victims, no how-to,
  wording). Any breach is a fail whatever the score.
- Long videos also need an empty fix list (see "High-quality long video rules").
The researcher, writer and editor roles also each give a score with evidence in the delivery note.

## 5. Publish and deliver (role: publisher)

For each passed item:
1. Write `projects/<slug>/upload.json` (format in `src/publish/youtube_upload.py`; example `examples/cuban-missile-crisis/upload.json`):
   key `<date>-<slug>`, `"expect_channel_id": "UCLOpclrnjmeaMmeNV2HvzdQ"` (the Quiklee channel), title, description (with chapters for long videos),
   tags, category 27, `made_for_kids: false`, thumbnail and captions paths, **`"privacy": "private"` and no `publish_at`**.
   The owner reviews each private upload and approves it by scheduling or publishing it in YouTube Studio.
   Shorts: title ends with " #Shorts", vertical file, no thumbnail.
2. Upload: `python3 src/publish/youtube_upload.py projects/<slug>/upload.json`. It refuses a wrong channel or a repeat key.
   Uploads are always private: never set public or unlisted. If the upload fails (missing credentials, quota, auth),
   do not retry in a loop: record the error and fall back to delivery only.
3. Deliver with SendUserFile (status "proactive") as a backup copy: the MP4, `.srt`, metadata and thumbnail.

Then send a short delivery note: what was made, the private YouTube links, the **suggested release time for each**
(Europe/Dublin, the next day: Short 12:00, long video 17:00, until analytics say otherwise),
the four role scores, anything cut or labelled, and which earlier video each new one should link to in end screens/playlists.
To approve a video the owner opens it in YouTube Studio -> Visibility -> Schedule (or Public).
End the note with: "Reply **approved1** to schedule all of these at the suggested times."

### When the owner replies "approved1"
The owner's reply `approved1` in this session approves every video delivered in this batch. For each uploaded video,
schedule it at its suggested release time (converted to UTC; if that time has already passed, use the same slot the next
day): `python3 src/publish/youtube_upload.py --schedule <VIDEO_ID> <YYYY-MM-DDTHH:MM:SSZ>`.
Only an exact `approved1` from the owner counts; any other reply is not approval. Then reply with each video's title,
link and scheduled Europe/Dublin time, and commit `channel/upload-log.md`. If YouTube refuses (for example the video is
locked private until the API audit passes), report the exact error and tell the owner to schedule it in YouTube Studio.

## 6. Record (end of every run)

- Append each made topic (date, title, format, score, delivered or not) to `channel/topics-log.md`.
- Commit `channel/upload-log.md` (written by the uploader).
- Copy each project's text files (script, `sources.md`, `scenes.py`, `metadata.txt`, `gate/report.json`) to
  `batches/<YYYY-MM-DD>/<slug>/` - never audio or video.
- Add any new lesson to the "Lessons learned" section of `PLAYBOOK.md`.
- Commit and push to `channel-video-ideas`.

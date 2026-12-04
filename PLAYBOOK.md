# Video Quality Playbook

Read this before any video work. Quality comes from a process followed on every video, not from one good prompt.
These rules apply to every Quiklee video and Short.

Each job has its own role: **researcher, writer, editor, quality checker, publisher**.
One rule is absolute: **nothing gets posted until the quality checker passes it.**

## Channel decisions (Quiklee, from 4 Dec 2026)

- **Channel:** Quiklee (formerly Stick to History; same YouTube channel, id `UCLOpclrnjmeaMmeNV2HvzdQ`).
  Niche: **real crime** told as animation (not hand-drawn; the new look is being set from the owner's reference video): heists, cons, frauds, prison escapes, gangsters,
  spies, cold cases, famous trials and the mistakes that got people caught.
- **Quality over speed.** The channel competes on depth, accuracy and craft, never on volume. A video that is not ready
  is held, not shipped. Never shorten research, skip a gate round or cut a fix to meet the schedule.
- **Pass bar: 90/100.** Ideas scoring below 90 are not built; videos scoring below 90 at the quality gate go back, not out.
- **Roles run as separate agents**, one per role, each returning a written scorecard (score, evidence, fixes).
- **Competitor study works from what is visible in search** (titles, views, dates, lengths, thumbnails, descriptions, chapters).
  Do not download other channels' videos. Use links or files the owner provides when available.
- **Brand:** dark case-board accents (charcoal `#22252b`, chalk `#f3efe6`, evidence red `#d23b2c`, tape yellow `#f2c230`)
  around the characters and lettering. Logo: the fingerprint Q (`channel/branding/`).
  Every long video ends on the Quiklee end card (`kit.end_card()`). The animation style may change once the owner's
  reference video has been studied; until then keep the rigged characters in `src/sketch/rig.py` for people.
- **Approval:** nightly uploads are private. The owner approves a batch by replying **approved1** in that night's session;
  only then are the videos scheduled at their suggested release times.
- **Cadence:** 1 long case every 3 days (long days are 15 Nov 2026 and every 3rd day after) and up to 1 Short a day.
  Long videos are the priority and get the run's full effort. A Short is only made if it meets the same bar; on a
  day when it cannot, no Short goes out.
- **Long videos are 8-12 minutes** and must be **flawless**: `gate_report.py` `"flawless": {"all": true}` (layout 0
  problems, no blank or frozen picture, every narration sentence verified) **and** an empty quality-checker fix list.
- **Voice:** Chatterbox narrator (`scripts/chatterbox_tts.py`, voice `assets/voices/narrator.wav`), every sentence
  checked by Whisper.
- The history videos already on the channel stay as they are; new videos are crime only.
Add a rule here every time something goes wrong, so the same mistake never happens twice.

## Crime rules (every video and Short)

1. **Facts and the law.** Two independent sources for every fact (court records, official reports, the FBI Vault,
   newspapers of record, published books by named authors). Use legal status exactly: "convicted", "charged",
   "acquitted", "suspected", "never charged". Never present an uncharged or acquitted living person as guilty.
   Unproven theories are labelled as theories, out loud and on screen.
2. **No gore.** Violence happens off-screen or as a symbol (a door closing, a chalk outline, a stamp). No blood,
   wounds, bodies, weapons pointed at the viewer, or crime-scene photos. Thumbnails and titles follow the same rule.
3. **Victims first.** Name victims with respect, never make a victim the joke, and never animate their suffering.
   No sexual crimes against anyone, and no cases where the victims were children.
4. **No how-to.** Describe what happened, never a repeatable method (no recipes, tools-and-steps, security bypasses).
5. **Don't glamorise.** The criminal is not the hero; show the cost and how it ended.
6. **Recent cases** (under about 25 years, or with living victims' families in the news): only with public court
   outcomes, and the researcher flags them for extra checking.
7. **Advertiser-friendly wording** in titles, thumbnails and the first 30 seconds: "case", "heist", "con", "escape",
   "the mistake that caught him" instead of graphic words.

## 1. Before you make anything

1. Score the idea out of 100: how hot it is right now, is there a name people search for, is there a story with stakes,
   has a bigger channel already done this angle, can we make it well. Only build ideas above the bar.
2. Search YouTube for the topic and list the top videos with views and dates. If big channels own it, find the angle nobody has used.
3. Study the best video on the topic: count cuts (median shot length, cuts in the first 60 seconds), note the first 10 seconds
   word by word, the on-screen text, the music, the length. Copy the craft, never the content. Numbers beat adjectives:
   "their shots last 1.6 s, ours 6.5 s" tells you what to fix.
4. If you can't make a click-worthy title and a thumbnail with one clear idea, the video won't get watched however good it is.
5. Anything you can't confirm twice comes out, or is clearly labelled as opinion or rumour.

## 2. While you build

- Voice or action on the very first frame; the promise of the video stated plainly; no slow intro or logo.
- A sentence spans 2 to 4 shots; change the picture whenever the idea changes.
- Style each video to suit its title (colour, fonts, music), not one fixed template for everything.
- On-screen text big and readable on a phone.
- "Subscribe for part 2 next week" beats "like and subscribe" (say it out loud, not just on screen). Ask a comment question
  people can actually answer ("pick one", "what did we miss?"), never a bare yes/no.
- Render a sample and check it before rendering the whole thing.

## 3. The quality gate (on the finished file, every time)

Check the rendered video, not the script or the plan. Most mistakes only show up in the final file:
a wrong shot under a caption, a mispronounced name, a missing end card.

- [ ] One frame from every shot on a single image. Check each: right person, right moment, nothing blurry, no stray logos or text cut off.
- [ ] Transcribe the audio (Whisper) and compare it word for word with the script; every name and number must be right.
- [ ] Captions, title card, end card, credits all present.
- [ ] Loudness around -14 LUFS, voice clearly above the music, no clipping.
- [ ] Format right for where it's going (vertical 1080x1920 for Shorts).
- [ ] Each claim on screen ties back to two sources.
- [ ] Each role scores it out of 100 with evidence and lists fixes. Anything below the bar goes back, not out.

## 4. After posting

- Post when the audience is online (YouTube Studio: "when your viewers are on YouTube"); decide the time per video, not by habit.
- Link videos together: end screens, playlists and Shorts' "related video" link, kept within the same topic so YouTube learns who the channel is for.
- Track click-through rate, average % viewed, and subscribers gained per 1,000 views. Write down what worked and add it to this playbook.

## Lessons learned (add one each time something goes wrong)

- HyperFrames' screenshot fallback (no chrome-headless-shell) produced ghosted/duplicated frames. Render with `src/render/capture.cjs` and always inspect frames from the final file.
- Kokoro read "1962" as "nineteen hundred and sixty-two". Years, decades and clock times are normalised in `scripts/kokoro_tts.py`; still verify with Whisper.
- First Cuban Missile Crisis render measured -23.3 LUFS; normalise final mixes to about -14 LUFS.

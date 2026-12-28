# Cloud Remote Agent Setup (`antigravity.google.com`)

This project renders **1080×1920 animated motivational stickman Shorts** using Python, Pillow, NumPy, `edge-tts`, and FFmpeg, then uploads and schedules 3 videos/day to YouTube via the YouTube Data API v3.

## 1. Push this folder to GitHub (without secrets)

`.gitignore` already blocks `.env`, `client_secret*.json`, `token*.json`, and `out/`.
Initialize a Git repo inside `stickman-shorts/` (do **not** commit `../client_secret_*.json`) and push it to a private GitHub repository.

## 2. Create a Remote Project on `antigravity.google.com`

> Cloud `/automation` schedules require **Google AI Pro** or **Google AI Ultra** (or an eligible Gemini Team / Workspace PAYG plan).

1. Open [antigravity.google.com](https://antigravity.google.com) and sign in.
2. Create a new **Remote Project** from your GitHub repository.
3. Antigravity automatically detects `.agents/environment.json` and runs `setup.sh` (which installs `ffmpeg`, `fonts-dejavu-core`, and `requirements.txt`) whenever a remote environment starts.

## 3. Add Your YouTube OAuth Environment Variables

Open **Project Settings → Environment → Environment variables** in your Remote Project and add these three variables (never paste them into prompts or Git):

- `YOUTUBE_CLIENT_ID` — `client_id` from your Google Cloud OAuth JSON
- `YOUTUBE_CLIENT_SECRET` — `client_secret` from your Google Cloud OAuth JSON
- `YOUTUBE_REFRESH_TOKEN` — your OAuth2 refresh token
- *(Optional, for automatic Facebook Page Reels crossposting)* `FACEBOOK_PAGE_ID` and `FACEBOOK_PAGE_ACCESS_TOKEN`

And under **Network secrets**, allow these outbound domains for scheduled cloud automations:
- `oauth2.googleapis.com, www.googleapis.com, youtubeanalytics.googleapis.com, speech.platform.bing.com, *.tts.speech.microsoft.com, graph.facebook.com, rupload.facebook.com`

### Two important YouTube OAuth checks
1. **Scopes:** For full self-managing automation (uploading Shorts, reading views/retention analytics, and replying to viewer comments), authorize your refresh token with:
   - `https://www.googleapis.com/auth/youtube.upload`
   - `https://www.googleapis.com/auth/youtube.readonly`
   - `https://www.googleapis.com/auth/yt-analytics.readonly`
   - `https://www.googleapis.com/auth/youtube.force-ssl`
2. **Unverified OAuth app Private lock & 7-day expiry:** If your Google Cloud OAuth consent screen (`youtubeshort-519019`) is in **Testing** mode, Google expires refresh tokens every 7 days and YouTube may force API-uploaded videos to stay **Private** until the app passes YouTube's OAuth verification audit.

## 4. Test Once & Enable Daily `/automation`

1. In your Remote Project chat, run a one-time dry run first:
   ```bash
   python3 run_daily.py --count 1 --dry-run
   ```
2. Then run `/automation` and set a **Daily** schedule (for example **5:00 AM Asia/Kolkata**) with this self-contained prompt:

```text
1. Run `python3 analytics_feedback.py` to pull our recent YouTube Shorts views, average view percentage/duration, and unanswered viewer comments into channel_insights.json.
2. Review channel_insights.json: identify which hooks, topics, and themes got the best retention and views, and reply warmly (1 short sentence, up to 5 replies) to genuine unanswered viewer comments using `python3 analytics_feedback.py --reply-to "<comment_id>" --reply-text "<reply>"` (skip spam/links).
3. Research 3 verified, high-retention story ideas today across distinct real-world pillars (never reuse generic clichés or repeat anything in `channel_insights.json`):
   - **Pillar A (Scientists / Inventors / Literature):** Real turning point from a scientist, mathematician, or classic novel (e.g., Ramanujan, Marie Curie, Tesla, APJ Abdul Kalam, Marcus Aurelius) verified with real facts/years.
   - **Pillar B (Athletes / Underdogs / Companies):** Real comeback or market-win story (e.g., how a player or company like Nvidia, Netflix, Jordan, or Virat Kohli turned near-failure into dominance).
   - **Pillar C (Visual Mindset / Habit Contrast):** Universal visual metaphor or habit comparison (`vertical_split`, `split_screen`, `multi_track`, or kindness/crowd story).
4. Write 3 original 16-30 second **vertical 1080x1920 Shorts** scripts into today_stories.json matching the schema in stories_bank.py. To keep the channel genuinely non-repetitive and maximize 80-90% retention so viewers don't swipe away, EVERY Short in the same day MUST open within 1.5 seconds with a visual shock or bold hook and use a DIFFERENT format, opening, ending, theme, facial expression arc, and situational `music_style`:
   - Short 1 (`"mode": "visual"`, `"music_style": "sad_piano"`, `"uplifting_dawn"`, or `"heartbreak_comeback"`): An emotional silent-subtitle story (no voiceover—use `subtitle` on each scene, expressive `hero_emotion`, translucent night lighting `streetlamp_rain` / `classroom_desk` / `rooftop_sunrise` with optional `dof_blur: true`, `"transition": "blink"`, `thermometer`, or closing `quote_card`).
   - Short 2 (`"mode": "visual"`, `"music_style": "tension_tick"` or `"dark_pulse"`): A visual comparison or market/crowd battle using `vertical_split` (left vs right, e.g. Old Giant vs New Challenger or 11:01 PM habit split), `split_screen` (top vs bottom), `multi_track` (3-4 lanes), or `crowd_count` (`blindfold_cliff`).
   - Short 3 (`"mode": "narrated"`, rotating `voice` across `en-US-AndrewNeural`, `en-US-ChristopherNeural`, `en-US-GuyNeural`, `en-US-JennyNeural`): A crisp narrated true story (scientist bio, founder comeback, or athlete turning point) or endurance `counter` (`gym_bar` + `pull_up`) with specific facts, expressive character emotions, and a punchy ending.
   - Supported actions: `walk`, `run`, `dig`, `carry`, `climb`, `sharpen`, `think`, `bow`, `kneel`, `study`, `pull_blindfold`, `breakthrough`, `celebrate`, `stand_tall`, `fall`, `bed_phone`, `pull_up`, `give_umbrella`, `walk_away_sad`.
   - Supported props: `rock_wall`, `diamonds`, `stairs`, `mountain`, `boulder`, `shadow_self`, `axe_tree`, `seed_concrete`, `hourglass`, `summit`, `brick_wall`, `money_stairs`, `vip_door`, `blindfold_cliff`, `desk_books`, `sunbeam`, `briefcase`, `streetlamp_rain`, `classroom_desk`, `gym_bar`, `bed_lamp`, `rooftop_sunrise`, `heart_break`, `light_bulb`.
   - Supported emotions & character styles (`hero_emotion` / `second_emotion`): `none`, `sad`, `heartbroken`, `angry`, `focused`, `determined`, `shocked`, `happy`, `winning`; optional `hero_gender` / `second_gender` (`"man"` or `"girl"`, e.g. `"girl"` for Marie Curie or two-character stories), `second_action`, `second_speech_bubble`, `dof_blur`, `transition` (`"crossfade"` / `"blink"`), `thermometer` HUD, and `quote_card`.
   - Supported themes: `dark_gold`, `storm_blue`, `ember_red`, `dawn_amber`, `midnight_indigo`, `rainy_slate`, `warm_classroom`.
   - **Custom Film-Grade Upgrades (Self-Improving Engine):** You are NOT limited to existing props, poses, or music presets. Whenever a story needs a new visual prop (e.g., telescope, microscope, cricket bat, rocket, silicon chip), custom character pose/action, lighting effect, or musical cue to match the narration/emotion like a real short film:
     1. Inspect `_compute_pose`, `_draw_stickman`, `_draw_environment_prop`, `_draw_translucent_lighting`, and `synthesize_ambient_wav` in `stickman_engine.py` and implement the new visual/audio capability cleanly.
     2. Add a test case in `tests/test_pipeline.py` and run `python3 -m py_compile stickman_engine.py stories_bank.py run_daily.py tests/test_pipeline.py && python3 -m pytest -q` until all tests pass.
     3. Before uploading, render with `--dry-run`, inspect key video frames visually (to confirm zero overlapping text/props) and verify `ffprobe` streams/duration.
     4. If Git push works in this environment, commit and push only tested code/test edits (`stickman_engine.py`, `stories_bank.py`, `tests/test_pipeline.py`) to `main` — NEVER stage or push `.env`, `out/`, `channel_insights.json`, `today_stories.json`, or tokens.
   - Never repeat titles, hooks, or story concepts already in `channel_insights.json` or `stories_bank.py`.
5. Run `python3 run_daily.py --count 3 --stories-file today_stories.json --schedule-ist` to render all 3 vertical 1080x1920 Shorts, verify every MP4 duration is under 60s, and schedule them to YouTube Shorts + StickMind Facebook Page Reels for 07:30, 13:30, and 19:30 IST.
6. Report channel stats, any comment replies posted, any new props/upgrades added to `stickman_engine.py`, and the 3 new titles, durations, YouTube Shorts URLs, and Facebook Reel URLs.
```

3. Run one test pass to record permissions (or use **Always proceed (Turbo)** in Remote Settings), then click **Enable** on the automation card.

> **Note on Auto-Upgrading Code in Remote Runs:** Because each scheduled run starts from your GitHub repository (or a branched remote workspace), pushing tested `stickman_engine.py` improvements back to `main` ensures every future daily run inherits new props and upgrades permanently (provided your GitHub integration allows write/push; if a run doesn't have push access, it will still use the upgrade for that run and report it so you or an interactive session can merge it).

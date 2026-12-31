# Cloud Remote Agent Setup (`antigravity.google.com`)

This project renders **1080×1920 animated motivational stickman Shorts** using Python, Pillow, NumPy, `edge-tts`, and FFmpeg, then uploads and schedules **2 high-retention videos/day (`08:00` and `19:00 IST`)** to YouTube via the YouTube Data API v3.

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
2. Then run `/automation` and set a **Daily** schedule (e.g., **5:30 AM Asia/Kolkata** for today's 08:00/19:00 IST slots, or **9:00 PM Asia/Kolkata** for tomorrow's 08:00/19:00 IST slots) with this self-contained prompt:

```text
1. Run `python3 analytics_feedback.py` to pull our recent YouTube Shorts views, average view percentage/duration, Top geographies (when populated), and unanswered viewer comments into channel_insights.json.
2. Review channel_insights.json: identify which hooks, topics, and formats achieved the highest retention/views, and reply warmly (1 short sentence, up to 5 replies) to genuine unanswered viewer comments using `python3 analytics_feedback.py --reply-to "<comment_id>" --reply-text "<reply>"` (skip spam/links).
3. Research 2 verified, high-retention story ideas today, rotating daily across 3 distinct real-world pillars (never reuse generic clichés or repeat anything in `channel_insights.json`):
   - **Pillar A (Scientists / Inventors / Literature):** Real turning point from a scientist, mathematician, or classic novel (e.g., Ramanujan, Marie Curie, Tesla, APJ Abdul Kalam, Marcus Aurelius) verified with real facts/years.
   - **Pillar B (Athletes / Underdogs / Companies):** Real comeback or market-win story (e.g., how a player or company like Nvidia, Netflix, Michael Jordan, or Virat Kohli turned near-failure into dominance).
   - **Pillar C (Visual Motivation / Discipline / Habit Contrast):** Contrarian focus/discipline hook or side-by-side habit contrast (`vertical_split`, `split_screen`, `multi_track`, `crowd_count`, or `gym_bar` grind)—NEVER soft charity/kindness fables like giving away an umbrella.
4. Write 2 original, tight 16-24 second **vertical 1080x1920 Shorts** scripts into today_stories.json matching the schema in stories_bank.py (only set `title`, `description`, and concise topic `tags` per Short—do NOT generate/upload thumbnails for Shorts; `youtube_uploader.py` automatically applies channel defaults: `Film and animation`, `English` Video/Title language, `Standard YouTube licence`, `Not Made for Kids`, `No paid promotion`, and StickMind default tags).
   - **Keep Viewers Watching Rules (target `Stayed to watch` > 70% first, working toward 80%):**
     - **Runtime & Factuality:** Keep every Short **under 24.0 seconds (`18–24s` ideal, 5–6 concise scenes, `voice_rate` `"+0%"` for natural `1.0x` human speech pace — NEVER speed up audio at `+14%` or `1.5x`)**. NEVER invent unverified dialogue, quotes, or claims (no made-up `"everyone begged"` or `"ADD MORE!"` lines—only state verified facts cleanly).
     - **Frame 1:** Start immediately in **bright `cartoon_3d` color** (`studio_teal`, `sunny_sky`, `sunset_coral`, `cyber_neon`, or `emerald_park`) on a big expressive face (`"camera": "close_up"`) or high-contrast `vertical_split` / active motion (`"chart": {"type": "cut_grid", ..., "falling": true}` / `coins` / action), with sound. Avoid dark/muddy opening scenes (`rainy_slate`, `midnight_indigo`, `dark_gold`) on Frame 1 so feed thumbnails pop, and NEVER open on a plain date, year, or title card (e.g., avoid `"APPLE, 1997"`).
     - **Hook:** Write 3 hooks and pick the strongest puzzle or surprise of ~8 words or fewer (e.g., `"Apple was dying. Why make less?"` or `"Why busy people never break through?"`). Save `"metadata": {"hook_type": "<puzzle|contrarian|loss|story>"}` on each story.
     - **Payoff & Loop:** Hold and answer the hook in the final third (never promise what the video doesn't deliver), show captions from the first word, and write the last line to loop naturally back into the first line.
     - **Movie-Ending Quote Card:** Close BOTH daily Shorts on a theatrical dark `quote_card` ending screen (`"quote_card": {"label": "<CONTEXT>", "text": "<Crisp takeaway or verified quote>", "author": "<Real Author or StickMind>"}`)—paired with matching spoken `narration` (in Narrated Shorts) or quiet piano ring-out (`"duration": 2.2`, `narration: ""` in Visual Shorts), so the final beat lands like a clean movie ending with zero cartoon clutter or caption boxes.
     - **Natural 1.0x Pace & Clarity (`3–4` smooth connected scenes, `5.0–7.0s` per beat):** Do NOT switch through 5–6 unrelated rooms/backgrounds every 2 seconds (it feels like a confusing fast slideshow). Keep ONE coherent world/theme per Short with ONE clear visual focal point (e.g., `goal_steps`, `vertical_split`, or a single steady story arc) so viewers understand the meaning instantly without clutter. Keep copy concise (`6–10` words per beat).
     - **Sound-Off Test & A/B Tracking:** Inspect the first 2 seconds visually (with sound off) before uploading—if the conflict isn't obvious or captions touch the character, fix before scheduling. `run_daily.py` logs `style` and `hook_type` to `history.json` so after 10+ uploads per style (`cartoon_3d` vs `classic`), compare `Stayed to watch` in `channel_insights.json` and keep what wins.
   - The 2 Shorts MUST stay distinct in format, opening, theme, expression, and `music_style`:
     - Short 1 (`08:00 IST` — `"mode": "visual"`, choosing `"tension_tick"`, `"dark_pulse"`, `"uplifting_dawn"`, or `"heartbreak_comeback"`): Pure **Visual Motivation / Discipline / Mindset Contrast** (`vertical_split` like `11:01 PM Excuses vs 5 AM Focus`, `split_screen` `Shortcut vs Daily Grind`, `multi_track` habit race, `crowd_count` `90% vs 10%`, or silent underdog comeback with `thermometer` + bold `subtitle`)—NO kindness fables, closing on a `quote_card`.
     - Short 2 (`19:00 IST` — `"mode": "narrated"`, rotating `voice` across `en-US-AndrewNeural`, `en-US-ChristopherNeural`, `en-US-GuyNeural`, `en-US-JennyNeural`): **True Motivational Comeback Story** (Pillar A scientist/inventor/author or Pillar B athlete/founder/company) or `counter` (`gym_bar` + `pull_up`) with specific verified facts, expressive character emotions, bright `cartoon_3d` `close_up` opening, and a closing `quote_card` (`narration` + `quote_card`) whose takeaway loops cleanly back into the opening hook.
   - **Vibrant 3D-Toon Visual Style (`style: "cartoon_3d"`):** Default to bright, 3D-shaded visuals on ALL opening scenes instead of dark night backgrounds so viewers stop swiping within 1.5s:
     - Set `"style": "cartoon_3d"` on each story (with automatic fallback to classic rendering if any custom 3D/color step fails).
     - Camera framing (`camera`): `"close_up"` (stage-bounded tight hero face crop keeping bottom caption zone clean), `"medium"`, `"zoom_in"`, `"zoom_out"`, or `"wide"` (default).
     - Bright primary themes (use for Frame 1 & main scenes): `studio_teal`, `sunny_sky`, `sunset_coral`, `cyber_neon`, `emerald_park` (use classic `storm_blue` / `ember_red` / `dawn_amber` / `warm_classroom` only briefly for mid-story setback/classroom beats).
     - Backdrops & outfits: `backdrop` (`"cozy_room"`, `"sunny_meadow"`, `"tech_office"`, `"stage_spotlight"`), `hero_outfit` (`{"sweater": "#f59e0b", "scarf": "#10b981", "shoes": "#3b82f6", "glasses": true}`), and `weather` (`"none"`, `"rain"`, `"confetti"`, `"sparks"`, `"coins"`).
     - Visual data charts (`chart`): `{"type": "loss_line"}`, `{"type": "cut_grid", "cols": 5, "rows": 3, "cut_ratio": 0.7, "keep_count": 4, "falling": false}` (set `"falling": true` for animated falling shelf objects on Frame 1, and always pass explicit `"keep_count"` so visual counts match narration 100%), `{"type": "grid_2x2", "cols": ["CONSUMER", "PRO"], "rows": ["DESK", "PORTABLE"]}`, or `{"type": "bars", "left_label": "1997", "left_value": "-$1.04B", "right_label": "1998", "right_value": "+$309M"}`.
     - Dynamic cast (`extra_characters`): Whenever a story needs teammates, bosses, teachers, rivals, or multiple characters, pass `extra_characters` (e.g. `[{"action": "point", "emotion": "angry", "outfit_color": "#38bdf8", "role_label": "BOSS", "speech_bubble": "CUT 70%!"}]`) — auto-spaced cleanly around the hero.
   - Supported actions: `walk`, `run`, `dig`, `carry`, `climb`, `sharpen`, `think`, `bow`, `kneel`, `study`, `pull_blindfold`, `breakthrough`, `celebrate`, `stand_tall`, `fall`, `bed_phone`, `pull_up`, `give_umbrella`, `walk_away_sad`.
   - Supported props: `rock_wall`, `diamonds`, `stairs`, `mountain`, `boulder`, `shadow_self`, `axe_tree`, `seed_concrete`, `hourglass`, `summit`, `brick_wall`, `money_stairs`, `vip_door`, `blindfold_cliff`, `desk_books`, `sunbeam`, `briefcase`, `streetlamp_rain`, `classroom_desk`, `gym_bar`, `bed_lamp`, `rooftop_sunrise`, `heart_break`, `light_bulb`, `radium_lab`, `silicon_chip`, `goal_steps`.
   - Supported emotions & character styles (`hero_emotion` / `second_emotion`): `none`, `sad`, `heartbroken`, `angry`, `focused`, `determined`, `shocked`, `happy`, `winning`; optional `hero_gender` / `second_gender` (`"man"` or `"girl"`), `second_action`, `second_speech_bubble`, `dof_blur`, `transition` (`"crossfade"` / `"blink"`), `thermometer` HUD, and `quote_card`.
   - **Custom Film-Grade Upgrades (Self-Improving Engine):** You are NOT limited to existing props, poses, or music presets. Whenever a story needs a new visual prop (e.g., telescope, microscope, cricket bat, rocket, silicon chip), custom character pose/action, lighting effect, or musical cue to match the narration/emotion like a real short film:
     1. Inspect `_compute_pose`, `_draw_stickman`, `_draw_environment_prop`, `_draw_translucent_lighting`, and `synthesize_ambient_wav` in `stickman_engine.py` and implement the new visual/audio capability cleanly.
     2. Add a test case in `tests/test_pipeline.py` and run `python3 -m py_compile stickman_engine.py stories_bank.py run_daily.py tests/test_pipeline.py && python3 -m pytest -q` until all tests pass.
     3. Before uploading, render with `--dry-run`, inspect key video frames visually (to confirm zero overlapping text/props) and verify `ffprobe` streams/duration.
     4. If Git push works in this environment, commit and push only tested code/test edits (`stickman_engine.py`, `stories_bank.py`, `tests/test_pipeline.py`) to `main` — NEVER stage or push `.env`, `out/`, `channel_insights.json`, `today_stories.json`, or tokens.
   - Never repeat titles, hooks, or story concepts already in `channel_insights.json` or `stories_bank.py`.
5. Run `python3 run_daily.py --count 2 --stories-file today_stories.json --schedule-ist --ist-slots "08:00,19:00"` to render both vertical 1080x1920 Shorts, verify every MP4 duration is under 60s, and schedule them to YouTube Shorts + StickMind Facebook Page Reels for 08:00 and 19:00 IST. *(Once channel_insights.json shows US/UK top geographies dominate >50%, adjust `--ist-slots` to `"18:30,22:30"`.)*
6. Report channel stats, any comment replies posted, any new props/upgrades added to `stickman_engine.py`, and the 2 new titles, durations, scheduled IST slots, YouTube Shorts URLs, and Facebook Reel URLs.
```

3. Run one test pass to record permissions (or use **Always proceed (Turbo)** in Remote Settings), then click **Enable** on the automation card.

> **Note on Auto-Upgrading Code in Remote Runs:** Because each scheduled run starts from your GitHub repository (or a branched remote workspace), pushing tested `stickman_engine.py` improvements back to `main` ensures every future daily run inherits new props and upgrades permanently (provided your GitHub integration allows write/push; if a run doesn't have push access, it will still use the upgrade for that run and report it so you or an interactive session can merge it).

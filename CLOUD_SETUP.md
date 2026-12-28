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
3. Research 3 trending motivational / self-improvement angles today and adapt our strategy toward what performs best on our channel.
4. Write 3 original 16-30 second motivational stickman parable scripts into today_stories.json matching the schema in stories_bank.py:
   - Make 2 of them universal `"mode": "visual"` Shorts (zero voiceover, music + pulse audio, fast 2-3 scene arc using `split_screen` tracks, `multi_track` 4-row comparisons, `crowd_count` blindfold/crowd metaphors, `speech_bubble`, spaced all-caps `label`, and `weather`: `"rain"`/`"sparks"`/`"confetti"`).
   - Make 1 of them `"mode": "narrated"` (voice `en-US-AndrewNeural` with a punchy 2-second hook).
   - Supported actions: `walk`, `run`, `dig`, `carry`, `climb`, `sharpen`, `think`, `bow`, `kneel`, `study`, `pull_blindfold`, `breakthrough`, `celebrate`, `stand_tall`, `fall`.
   - Supported props: `rock_wall`, `diamonds`, `stairs`, `mountain`, `boulder`, `shadow_self`, `axe_tree`, `seed_concrete`, `hourglass`, `summit`, `brick_wall`, `money_stairs`, `vip_door`, `blindfold_cliff`, `desk_books`, `sunbeam`, `briefcase`.
5. Run `python3 run_daily.py --count 3 --stories-file today_stories.json --schedule-ist` to render all 3 vertical 1080x1920 Shorts, verify every MP4 duration is under 60s, and schedule them to YouTube Shorts + StickMind Facebook Page Reels for 07:30, 13:30, and 19:30 IST.
6. Report channel stats, any comment replies posted, and the 3 new titles, durations, YouTube Shorts URLs, and Facebook Reel URLs.
```

3. Run one test pass to record permissions (or use **Always proceed (Turbo)** in Remote Settings), then click **Enable** on the automation card.

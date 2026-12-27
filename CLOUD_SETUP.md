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

### Two important YouTube OAuth checks
1. **Analytics scope:** Your current refresh token has `youtube.upload` scope (sufficient for uploading and scheduling via `videos.insert`), which is why channel/analytics reads return `403 ACCESS_TOKEN_SCOPE_INSUFFICIENT`. If you also want the daily agent to read view counts and subscriber stats automatically, generate a new refresh token with:
   - `https://www.googleapis.com/auth/youtube.upload`
   - `https://www.googleapis.com/auth/youtube.readonly`
   - `https://www.googleapis.com/auth/yt-analytics.readonly`
   *(Alternatively, finish connecting the Zapier YouTube integration for analytics reads.)*
2. **Unverified OAuth app Private lock:** If your Google Cloud OAuth consent screen (`youtubeshort-519019`) is still unverified / in Testing mode, YouTube may force API-uploaded videos to stay **Private** until the app passes YouTube's OAuth verification audit. Run one test upload first to confirm whether scheduled public publishing is permitted on your project.

## 4. Test Once & Enable Daily `/automation`

1. In your Remote Project chat, run a one-time dry run first:
   ```bash
   python3 run_daily.py --count 1 --dry-run
   ```
2. Then run `/automation` and set a **Daily** schedule (for example **5:30 AM Asia/Kolkata**) with this self-contained prompt:

```text
Research 3 trending motivational / self-improvement topics today (focusing on consistency, discipline, focus, overcoming failure, or mindset).
Write 3 original 25-35 second motivational stickman parable scripts into today_stories.json matching the schema in stories_bank.py (each with 4 scenes using supported actions: walk, run, dig, carry, climb, sharpen, think, breakthrough, celebrate; and props: rock_wall, diamonds, stairs, mountain, boulder, shadow_self, axe_tree, seed_concrete, hourglass, summit).
Run `python3 run_daily.py --count 3 --stories-file today_stories.json --schedule-ist` to render all 3 vertical 1080x1920 Shorts with voiceover and ambient audio, verify every MP4 duration is under 60s, and upload/schedule them to YouTube for 07:30, 13:30, and 19:30 IST.
Report the generated titles, durations, and YouTube Shorts URLs.
```

3. Run one test pass to record permissions (or use **Always proceed (Turbo)** in Remote Settings), then click **Enable** on the automation card.

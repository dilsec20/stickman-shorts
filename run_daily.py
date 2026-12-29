"""Daily orchestrator: pick/load daily stories, render Shorts MP4s, and upload/schedule to YouTube."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from facebook_uploader import load_facebook_credentials, upload_facebook_reel
from stickman_engine import StorySpec, probe_duration, render_story_to_mp4
from stories_bank import BUILTIN_STORIES, load_stories_from_json
from youtube_uploader import load_credentials, upload_short

IST = timezone(timedelta(hours=5, minutes=30))
DEFAULT_SLOTS_IST = [(8, 0), (19, 0)]


def parse_ist_slots(raw: str) -> list[tuple[int, int]]:
    """Parse comma-separated HH:MM IST schedule slots into sorted (hour, minute) tuples."""
    slots: list[tuple[int, int]] = []
    for part in raw.split(","):
        item = part.strip()
        if not item:
            continue
        if ":" not in item:
            raise ValueError(f"Invalid IST slot {item!r}: expected HH:MM")
        hr_str, mn_str = item.split(":", 1)
        if not (hr_str.isdigit() and mn_str.isdigit()):
            raise ValueError(f"Invalid IST slot {item!r}: expected numeric HH:MM")
        hr, mn = int(hr_str), int(mn_str)
        if not (0 <= hr <= 23 and 0 <= mn <= 59):
            raise ValueError(f"Invalid IST slot {item!r}: hour must be 0-23 and minute 0-59")
        slots.append((hr, mn))
    if not slots:
        raise ValueError("At least one HH:MM IST slot is required")
    return sorted(set(slots))


def load_history(history_path: Path) -> dict[str, Any]:
    if history_path.exists():
        return json.loads(history_path.read_text(encoding="utf-8"))
    return {"uploaded_ids": [], "runs": []}


def save_history(history_path: Path, data: dict[str, Any]) -> None:
    history_path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def select_stories(candidates: list[StorySpec], used_ids: set[str], count: int) -> list[StorySpec]:
    fresh = [s for s in candidates if s.id not in used_ids]
    if len(fresh) >= count:
        return fresh[:count]
    # Wrap around only if built-in bank is exhausted
    remainder = [s for s in candidates if s not in fresh]
    return (fresh + remainder)[:count]


def compute_schedule_slots_utc(
    count: int,
    now_utc: datetime | None = None,
    slots_ist: list[tuple[int, int]] | None = None,
) -> list[str]:
    """Compute next `count` spaced IST publish times formatted as ISO-8601 UTC strings."""
    now_ist = (now_utc or datetime.now(timezone.utc)).astimezone(IST)
    active_slots = slots_ist or DEFAULT_SLOTS_IST
    day_offset = 0
    slots_utc: list[str] = []
    while len(slots_utc) < count:
        target_date = (now_ist + timedelta(days=day_offset)).date()
        for hr, mn in active_slots:
            cand = datetime(target_date.year, target_date.month, target_date.day, hr, mn, tzinfo=IST)
            if cand > now_ist + timedelta(minutes=15):
                slots_utc.append(cand.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
                if len(slots_utc) >= count:
                    break
        day_offset += 1
    return slots_utc


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate and upload daily motivational stickman Shorts.")
    parser.add_argument("--count", type=int, default=2, help="Number of Shorts to generate (default: 2)")
    parser.add_argument("--stories-file", type=Path, help="Optional JSON file with custom stories")
    parser.add_argument("--out-dir", type=Path, default=Path("out"), help="Output directory for rendered MP4s")
    parser.add_argument("--history-file", type=Path, default=Path("history.json"), help="Deduplication history file")
    parser.add_argument("--client-secret-file", type=Path, help="Optional local client_secret JSON file")
    parser.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    parser.add_argument("--schedule-ist", action="store_true", help="Schedule uploads using --ist-slots (default 08:00/19:00 IST)")
    parser.add_argument("--ist-slots", default="08:00,19:00", help="Comma-separated HH:MM IST slots (default: 08:00,19:00)")
    parser.add_argument("--skip-facebook", action="store_true", help="Skip Facebook Page Reel crossposting even if configured")
    parser.add_argument("--dry-run", action="store_true", help="Render videos only without uploading to YouTube")
    args = parser.parse_args()

    candidates = load_stories_from_json(args.stories_file) if args.stories_file else BUILTIN_STORIES
    history = load_history(args.history_file)
    chosen = select_stories(candidates, set(history.get("uploaded_ids", [])), args.count)

    slots_ist = parse_ist_slots(args.ist_slots)
    slots: list[str | None] = (
        list(compute_schedule_slots_utc(len(chosen), slots_ist=slots_ist))
        if args.schedule_ist
        else [None] * len(chosen)
    )
    creds = None if args.dry_run else load_credentials(args.client_secret_file)
    fb_creds = None if (args.dry_run or args.skip_facebook) else load_facebook_credentials()

    run_records: list[dict[str, Any]] = []
    date_tag = datetime.now(IST).strftime("%Y-%m-%d")

    for story, publish_at in zip(chosen, slots):
        mp4_path = args.out_dir / f"{date_tag}_{story.id}.mp4"
        print(f"[render] {story.id} -> {mp4_path}")
        render_story_to_mp4(story, mp4_path)
        dur = probe_duration(mp4_path)
        print(f"[verify] rendered {mp4_path.name} ({dur:.2f}s, {mp4_path.stat().st_size} bytes)")

        record: dict[str, Any] = {
            "id": story.id,
            "title": story.title,
            "hook": story.hook,
            "mode": story.mode,
            "style": story.style,
            "hook_type": str((story.metadata or {}).get("hook_type", "")),
            "file": str(mp4_path),
            "duration_sec": round(dur, 2),
            "publish_at": publish_at,
        }
        if not args.dry_run and creds is not None:
            up = upload_short(
                video_path=mp4_path,
                title=story.title,
                description=story.description,
                tags=story.tags,
                creds=creds,
                privacy_status=args.privacy,
                publish_at_iso=publish_at,
            )
            record["upload"] = up
            print(f"[upload] {up['url']} (privacy={up['privacy_status']}, publishAt={up['publish_at']})")
            if fb_creds is not None:
                try:
                    fb_up = upload_facebook_reel(
                        video_path=mp4_path,
                        title=story.title,
                        description=story.description,
                        creds=fb_creds,
                        publish_at_iso=publish_at,
                    )
                    record["facebook_reel"] = fb_up
                    print(f"[facebook] {fb_up['url']} (state={fb_up['video_state']})")
                except Exception as exc:
                    record["facebook_error"] = str(exc)
                    print(f"[facebook-error] {exc}")
            history.setdefault("uploaded_ids", []).append(story.id)

        run_records.append(record)

    history.setdefault("runs", []).append({"date_ist": date_tag, "dry_run": args.dry_run, "items": run_records})
    save_history(args.history_file, history)
    print(json.dumps(run_records, indent=2))


if __name__ == "__main__":
    main()

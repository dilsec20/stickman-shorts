"""Fetch YouTube channel stats, video retention analytics, and viewer comments for daily feedback."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import requests

from youtube_uploader import exchange_refresh_token, load_credentials

YT_DATA_BASE = "https://www.googleapis.com/youtube/v3"
YT_ANALYTICS_BASE = "https://youtubeanalytics.googleapis.com/v2/reports"


def _auth_get(url: str, access_token: str, params: dict[str, Any]) -> dict[str, Any]:
    resp = requests.get(
        url,
        headers={"Authorization": f"Bearer {access_token}"},
        params=params,
        timeout=25,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"GET {url} failed ({resp.status_code}): {resp.text}")
    return resp.json()


def fetch_channel_summary(access_token: str) -> dict[str, Any]:
    data = _auth_get(
        f"{YT_DATA_BASE}/channels",
        access_token,
        {"part": "snippet,statistics,contentDetails", "mine": "true"},
    )
    items = data.get("items", [])
    if not items:
        raise RuntimeError("No YouTube channel found for the authorized Google account.")
    ch = items[0]
    return {
        "channel_id": ch["id"],
        "title": ch["snippet"].get("title", ""),
        "custom_url": ch["snippet"].get("customUrl", ""),
        "statistics": ch.get("statistics", {}),
        "uploads_playlist_id": ch.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads", ""),
    }


def fetch_recent_videos(access_token: str, uploads_playlist_id: str, limit: int = 15) -> list[dict[str, Any]]:
    if not uploads_playlist_id:
        return []
    pl = _auth_get(
        f"{YT_DATA_BASE}/playlistItems",
        access_token,
        {"part": "contentDetails", "playlistId": uploads_playlist_id, "maxResults": min(50, limit)},
    )
    video_ids = [it["contentDetails"]["videoId"] for it in pl.get("items", []) if "contentDetails" in it]
    if not video_ids:
        return []

    vids = _auth_get(
        f"{YT_DATA_BASE}/videos",
        access_token,
        {"part": "snippet,statistics,contentDetails,status", "id": ",".join(video_ids)},
    )
    results: list[dict[str, Any]] = []
    for v in vids.get("items", []):
        stats = v.get("statistics", {})
        results.append(
            {
                "video_id": v["id"],
                "title": v["snippet"].get("title", ""),
                "published_at": v["snippet"].get("publishedAt", ""),
                "privacy_status": v.get("status", {}).get("privacyStatus", ""),
                "publish_at": v.get("status", {}).get("publishAt"),
                "duration": v.get("contentDetails", {}).get("duration", ""),
                "views": int(stats.get("viewCount", 0)),
                "likes": int(stats.get("likeCount", 0)),
                "comments": int(stats.get("commentCount", 0)),
            }
        )
    return results


def fetch_video_retention(access_token: str, days: int = 14, limit: int = 15) -> dict[str, dict[str, Any]]:
    """Query YouTube Analytics v2 per-video metrics. Returns map keyed by video_id."""
    end_dt = datetime.now(timezone.utc).date()
    start_dt = end_dt - timedelta(days=days)
    resp = requests.get(
        YT_ANALYTICS_BASE,
        headers={"Authorization": f"Bearer {access_token}"},
        params={
            "ids": "channel==MINE",
            "startDate": start_dt.isoformat(),
            "endDate": end_dt.isoformat(),
            "metrics": "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,subscribersGained",
            "dimensions": "video",
            "sort": "-views",
            "maxResults": limit,
        },
        timeout=25,
    )
    if resp.status_code != 200:
        return {"_error": {"status": resp.status_code, "message": resp.text}}

    payload = resp.json()
    headers = [col["name"] for col in payload.get("columnHeaders", [])]
    by_video: dict[str, dict[str, Any]] = {}
    for row in payload.get("rows", []):
        rec = dict(zip(headers, row))
        vid = str(rec.pop("video", ""))
        if vid:
            by_video[vid] = rec
    return by_video


def fetch_top_geographies(
    access_token: str, days: int = 28, limit: int = 15
) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """Query YouTube Analytics v2 country breakdown. Returns (rows, error)."""
    end_dt = datetime.now(timezone.utc).date()
    start_dt = end_dt - timedelta(days=days)
    resp = requests.get(
        YT_ANALYTICS_BASE,
        headers={"Authorization": f"Bearer {access_token}"},
        params={
            "ids": "channel==MINE",
            "startDate": start_dt.isoformat(),
            "endDate": end_dt.isoformat(),
            "metrics": "views,estimatedMinutesWatched,averageViewPercentage",
            "dimensions": "country",
            "sort": "-views",
            "maxResults": limit,
        },
        timeout=25,
    )
    if resp.status_code != 200:
        return [], {"status": resp.status_code, "message": resp.text}

    payload = resp.json()
    headers = [col["name"] for col in payload.get("columnHeaders", [])]
    rows: list[dict[str, Any]] = [dict(zip(headers, row)) for row in payload.get("rows", [])]
    total_views = sum(int(r.get("views", 0) or 0) for r in rows)
    for row in rows:
        views = int(row.get("views", 0) or 0)
        row["view_share_pct"] = round(100.0 * views / total_views, 1) if total_views > 0 else 0.0
    return rows, None


def fetch_recent_comments(access_token: str, channel_id: str, limit: int = 20) -> list[dict[str, Any]]:
    resp = requests.get(
        f"{YT_DATA_BASE}/commentThreads",
        headers={"Authorization": f"Bearer {access_token}"},
        params={
            "part": "snippet,replies",
            "allThreadsRelatedToChannelId": channel_id,
            "maxResults": min(100, limit),
            "order": "time",
        },
        timeout=25,
    )
    if resp.status_code != 200:
        return []
    out: list[dict[str, Any]] = []
    for item in resp.json().get("items", []):
        top = item.get("snippet", {}).get("topLevelComment", {})
        snip = top.get("snippet", {})
        out.append(
            {
                "comment_id": top.get("id", ""),
                "video_id": snip.get("videoId", ""),
                "author": snip.get("authorDisplayName", ""),
                "text": snip.get("textDisplay", ""),
                "like_count": int(snip.get("likeCount", 0)),
                "reply_count": int(item.get("snippet", {}).get("totalReplyCount", 0)),
                "published_at": snip.get("publishedAt", ""),
            }
        )
    return out


def post_comment_reply(access_token: str, parent_comment_id: str, text: str) -> dict[str, Any]:
    """Post a reply to a top-level YouTube comment (requires youtube.force-ssl scope)."""
    resp = requests.post(
        f"{YT_DATA_BASE}/comments",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8",
        },
        params={"part": "snippet"},
        json={
            "snippet": {
                "parentId": parent_comment_id,
                "textOriginal": text.strip()[:500],
            }
        },
        timeout=25,
    )
    if resp.status_code not in (200, 201):
        raise RuntimeError(f"Posting reply failed ({resp.status_code}): {resp.text}")
    data = resp.json()
    return {"reply_id": data.get("id"), "parent_id": parent_comment_id}


def build_channel_report(access_token: str, days: int = 14, limit: int = 15) -> dict[str, Any]:
    channel = fetch_channel_summary(access_token)
    videos = fetch_recent_videos(access_token, channel["uploads_playlist_id"], limit=limit)
    retention = fetch_video_retention(access_token, days=days, limit=limit)
    top_geographies, geography_error = fetch_top_geographies(access_token, days=max(days, 28), limit=limit)
    comments = fetch_recent_comments(access_token, channel["channel_id"], limit=20)

    analytics_error = retention.pop("_error", None)
    for v in videos:
        if v["video_id"] in retention:
            v["analytics"] = retention[v["video_id"]]

    unanswered = [c for c in comments if c["reply_count"] == 0]
    return {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "channel": channel,
        "recent_videos": videos,
        "top_geographies": top_geographies,
        "recent_comments": comments,
        "unanswered_comments": unanswered,
        "analytics_error": analytics_error,
        "geography_error": geography_error,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch YouTube analytics & comments or reply to a comment.")
    parser.add_argument("--days", type=int, default=14, help="Analytics lookback window in days (default: 14)")
    parser.add_argument("--limit", type=int, default=15, help="Max recent videos to inspect (default: 15)")
    parser.add_argument("--out", type=Path, default=Path("channel_insights.json"), help="Output report JSON path")
    parser.add_argument("--client-secret-file", type=Path, help="Optional local client_secret JSON file")
    parser.add_argument("--reply-to", help="Optional top-level comment_id to reply to")
    parser.add_argument("--reply-text", help="Reply text when using --reply-to")
    args = parser.parse_args()

    creds = load_credentials(args.client_secret_file)
    access_token = exchange_refresh_token(creds)

    if args.reply_to:
        if not args.reply_text:
            raise SystemExit("--reply-text is required with --reply-to")
        res = post_comment_reply(access_token, args.reply_to, args.reply_text)
        print(json.dumps(res, indent=2))
        return

    report = build_channel_report(access_token, days=args.days, limit=args.limit)
    args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

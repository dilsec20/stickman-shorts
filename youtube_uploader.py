"""Lightweight YouTube Data API v3 resumable uploader using OAuth2 refresh tokens."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_INIT_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
CHUNK_SIZE = 8 * 1024 * 1024
DEFAULT_CHANNEL_TAGS = [
    "StickMind",
    "stickman animation",
    "motivational shorts",
    "stickman motivational story",
    "daily motivation",
    "self improvement",
    "discipline mindset",
    "consistency motivation",
    "focus and discipline",
    "mindset shift",
    "personal growth shorts",
    "motivational animation",
]


@dataclass
class YouTubeCredentials:
    client_id: str
    client_secret: str
    refresh_token: str


def load_credentials(client_secret_file: Path | None = None) -> YouTubeCredentials:
    """Load OAuth credentials from environment variables (preferred for cloud) or optional JSON file."""
    client_id = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
    client_secret = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
    refresh_token = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()

    if client_secret_file and client_secret_file.exists():
        raw = json.loads(client_secret_file.read_text(encoding="utf-8"))
        section = raw.get("web") or raw.get("installed") or raw
        client_id = client_id or section.get("client_id", "").strip()
        client_secret = client_secret or section.get("client_secret", "").strip()

    missing = [
        name
        for name, val in [
            ("YOUTUBE_CLIENT_ID", client_id),
            ("YOUTUBE_CLIENT_SECRET", client_secret),
            ("YOUTUBE_REFRESH_TOKEN", refresh_token),
        ]
        if not val
    ]
    if missing:
        raise RuntimeError(f"Missing YouTube OAuth credentials: {', '.join(missing)}")

    return YouTubeCredentials(
        client_id=client_id,
        client_secret=client_secret,
        refresh_token=refresh_token,
    )


def exchange_refresh_token(creds: YouTubeCredentials) -> str:
    """Exchange OAuth2 refresh token for a short-lived access token."""
    resp = requests.post(
        TOKEN_URL,
        data={
            "client_id": creds.client_id,
            "client_secret": creds.client_secret,
            "refresh_token": creds.refresh_token,
            "grant_type": "refresh_token",
        },
        timeout=20,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"OAuth token exchange failed ({resp.status_code}): {resp.text}")
    payload = resp.json()
    token = payload.get("access_token")
    if not token:
        raise RuntimeError("OAuth token response missing access_token")
    return str(token)


def _merge_tags(topic_tags: list[str], max_total_chars: int = 460) -> list[str]:
    """Combine story-specific tags with StickMind default tags within YouTube's 500-char tag budget."""
    merged: list[str] = []
    seen: set[str] = set()
    total_chars = 0
    for raw in [*topic_tags, *DEFAULT_CHANNEL_TAGS]:
        tag = raw.strip()
        key = tag.lower()
        if not tag or key in seen:
            continue
        cost = len(tag) + (2 if " " in tag else 0) + (1 if merged else 0)
        if total_chars + cost > max_total_chars:
            continue
        merged.append(tag)
        seen.add(key)
        total_chars += cost
    return merged


def build_video_metadata(
    title: str,
    description: str,
    tags: list[str],
    privacy_status: str = "public",
    publish_at_iso: str | None = None,
    category_id: str = "1",
) -> dict[str, Any]:
    """Build YouTube Videos: insert snippet and status body (only title, description, tags needed per Short)."""
    clean_title = title.strip()[:100]
    if "#shorts" not in description.lower():
        description = f"{description.strip()}\n\n#Shorts #Motivation #StickmanAnimation"

    status: dict[str, Any] = {
        "selfDeclaredMadeForKids": False,
        "license": "youtube",
    }
    if publish_at_iso:
        # YouTube Data API requires privacyStatus='private' when publishAt is specified.
        status["privacyStatus"] = "private"
        status["publishAt"] = publish_at_iso
    else:
        status["privacyStatus"] = privacy_status

    return {
        "snippet": {
            "title": clean_title,
            "description": description.strip()[:5000],
            "tags": _merge_tags(tags),
            "categoryId": category_id,
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en",
        },
        "status": status,
        "paidProductPlacementDetails": {
            "hasPaidProductPlacement": False,
        },
    }


def upload_short(
    video_path: Path,
    title: str,
    description: str,
    tags: list[str],
    creds: YouTubeCredentials,
    privacy_status: str = "public",
    publish_at_iso: str | None = None,
) -> dict[str, Any]:
    """Upload a local MP4 file to YouTube using resumable upload."""
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    access_token = exchange_refresh_token(creds)
    file_size = video_path.stat().st_size
    body = build_video_metadata(
        title=title,
        description=description,
        tags=tags,
        privacy_status=privacy_status,
        publish_at_iso=publish_at_iso,
    )

    init_resp = requests.post(
        UPLOAD_INIT_URL,
        params={"uploadType": "resumable", "part": "snippet,status,paidProductPlacementDetails"},
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(file_size),
            "X-Upload-Content-Type": "video/mp4",
        },
        json=body,
        timeout=30,
    )
    if init_resp.status_code not in (200, 201):
        raise RuntimeError(f"YouTube resumable init failed ({init_resp.status_code}): {init_resp.text}")

    upload_url = init_resp.headers.get("Location")
    if not upload_url:
        raise RuntimeError("YouTube resumable init missing Location upload URL")

    with video_path.open("rb") as fh:
        offset = 0
        while offset < file_size:
            chunk = fh.read(CHUNK_SIZE)
            end = offset + len(chunk) - 1
            put_resp = requests.put(
                upload_url,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Length": str(len(chunk)),
                    "Content-Range": f"bytes {offset}-{end}/{file_size}",
                    "Content-Type": "video/mp4",
                },
                data=chunk,
                timeout=120,
            )
            if put_resp.status_code in (200, 201):
                result = put_resp.json()
                return {
                    "video_id": result.get("id"),
                    "url": f"https://www.youtube.com/shorts/{result.get('id')}",
                    "privacy_status": result.get("status", {}).get("privacyStatus"),
                    "publish_at": result.get("status", {}).get("publishAt"),
                }
            if put_resp.status_code != 308:
                raise RuntimeError(f"YouTube chunk upload failed ({put_resp.status_code}): {put_resp.text}")
            offset = end + 1

    raise RuntimeError("Upload finished loop without final YouTube response")

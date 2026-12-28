"""Facebook Page Reels uploader using the Meta Graph API v21.0."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

GRAPH_BASE = "https://graph.facebook.com/v21.0"


@dataclass
class FacebookCredentials:
    page_id: str
    access_token: str


def _read_dotenv(dotenv_path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not dotenv_path.exists():
        return values
    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        values[key.strip()] = val.strip().strip('"').strip("'")
    return values


def load_facebook_credentials(dotenv_path: Path | None = Path(".env")) -> FacebookCredentials | None:
    """Load Facebook Page credentials from env vars or .env; return None if unconfigured."""
    dotenv = _read_dotenv(dotenv_path) if dotenv_path else {}
    page_id = (
        os.environ.get("FACEBOOK_PAGE_ID")
        or os.environ.get("FB_PAGE_ID")
        or dotenv.get("FACEBOOK_PAGE_ID")
        or dotenv.get("FB_PAGE_ID")
        or ""
    ).strip()
    token = (
        os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN")
        or os.environ.get("FB_PAGE_ACCESS_TOKEN")
        or dotenv.get("FACEBOOK_PAGE_ACCESS_TOKEN")
        or dotenv.get("FB_PAGE_ACCESS_TOKEN")
        or ""
    ).strip()
    if not page_id or not token:
        return None
    return FacebookCredentials(page_id=page_id, access_token=token)


def build_reel_finish_params(
    video_id: str,
    title: str,
    description: str,
    access_token: str,
    publish_at_iso: str | None = None,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    """Build finish-phase parameters for Meta Page Reels API."""
    clean_desc = f"{title.replace('#Shorts', '').strip()}\n\n{description.strip()}"
    if "#reels" not in clean_desc.lower():
        clean_desc = f"{clean_desc}\n\n#Reels #Motivation #StickmanAnimation"

    params: dict[str, Any] = {
        "upload_phase": "finish",
        "video_id": video_id,
        "title": title.replace("#Shorts", "").strip()[:255],
        "description": clean_desc[:2200],
        "access_token": access_token,
    }

    if publish_at_iso:
        dt = datetime.fromisoformat(publish_at_iso.replace("Z", "+00:00"))
        ref = now_utc or datetime.now(timezone.utc)
        # Meta requires scheduled_publish_time at least 10 minutes in the future.
        if (dt - ref).total_seconds() >= 660:
            params["video_state"] = "SCHEDULED"
            params["scheduled_publish_time"] = int(dt.timestamp())
            return params

    params["video_state"] = "PUBLISHED"
    return params


def upload_facebook_reel(
    video_path: Path,
    title: str,
    description: str,
    creds: FacebookCredentials,
    publish_at_iso: str | None = None,
) -> dict[str, Any]:
    """Upload a vertical MP4 as a Facebook Page Reel via the 3-step Graph API flow."""
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    start_resp = requests.post(
        f"{GRAPH_BASE}/{creds.page_id}/video_reels",
        data={"upload_phase": "start", "access_token": creds.access_token},
        timeout=30,
    )
    if start_resp.status_code != 200:
        raise RuntimeError(f"Facebook Reel start failed ({start_resp.status_code}): {start_resp.text}")

    start_data = start_resp.json()
    video_id = str(start_data.get("video_id", ""))
    upload_url = str(start_data.get("upload_url", ""))
    if not video_id or not upload_url:
        raise RuntimeError(f"Facebook Reel start missing video_id/upload_url: {start_data}")

    file_size = video_path.stat().st_size
    with video_path.open("rb") as fh:
        up_resp = requests.post(
            upload_url,
            headers={
                "Authorization": f"OAuth {creds.access_token}",
                "offset": "0",
                "file_size": str(file_size),
            },
            data=fh,
            timeout=180,
        )
    if up_resp.status_code != 200:
        raise RuntimeError(f"Facebook Reel binary upload failed ({up_resp.status_code}): {up_resp.text}")

    finish_params = build_reel_finish_params(
        video_id=video_id,
        title=title,
        description=description,
        access_token=creds.access_token,
        publish_at_iso=publish_at_iso,
    )
    fin_resp = requests.post(
        f"{GRAPH_BASE}/{creds.page_id}/video_reels",
        data=finish_params,
        timeout=30,
    )
    if fin_resp.status_code != 200:
        raise RuntimeError(f"Facebook Reel finish failed ({fin_resp.status_code}): {fin_resp.text}")

    return {
        "video_id": video_id,
        "url": f"https://www.facebook.com/reel/{video_id}",
        "video_state": finish_params["video_state"],
        "scheduled_publish_time": finish_params.get("scheduled_publish_time"),
        "response": fin_resp.json(),
    }

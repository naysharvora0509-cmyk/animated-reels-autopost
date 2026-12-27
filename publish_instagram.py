"""Automated Instagram Reels publisher via Meta Graph API v21.0 (zero external dependencies).

Designed to run inside GitHub Actions on a daily cron (12:30 PM & 7:30 PM IST):
  - Reads IG_USER_ID, IG_ACCESS_TOKEN, and PUBLIC_VIDEO_BASE_URL from env vars.
  - Exits cleanly (status 0) if secrets haven't been added yet so Actions won't spam errors.
  - Picks the next pending Instagram Reel whose scheduled UTC timestamp has arrived.
  - Uploads via Meta container API, polls status_code until FINISHED (up to 180s), then publishes.
  - Saves updated status + instagram_media_id back to ig_schedule.json.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

SCHEDULE_PATH = os.environ.get("SCHEDULE_PATH", "ig_schedule.json")
GRAPH_VERSION = "v21.0"


def _http_json(url, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if payload is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Meta Graph API HTTP {err.code}: {detail}") from err


def main():
    ig_user = os.environ.get("IG_USER_ID", "").strip()
    ig_token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    base_url = os.environ.get("PUBLIC_VIDEO_BASE_URL", "").strip().rstrip("/")

    if not (ig_user and ig_token and base_url):
        print(
            "Instagram secrets not configured yet (need IG_USER_ID and IG_ACCESS_TOKEN "
            "in GitHub Actions Secrets). Exiting cleanly until secrets are added."
        )
        return

    with open(SCHEDULE_PATH, encoding="utf-8") as f:
        entries = json.load(f)

    now = datetime.now(timezone.utc)
    force_next = os.environ.get("FORCE_PUBLISH_NEXT", "").lower() in ("1", "true", "yes")
    pending = [e for e in entries if e.get("status") == "pending"]
    if not pending:
        print("All queued Instagram Reels are already published!")
        return

    if force_next:
        due = pending[:1]
        print(f"Manual FORCE_PUBLISH_NEXT enabled -> publishing {due[0]['filename']}")
    else:
        due = [
            e for e in pending
            if datetime.fromisoformat(e["publish_utc_iso"].replace("Z", "+00:00")) <= now
        ]
    if not due:
        nxt = pending[0]
        print(f"No Instagram Reels due right now (UTC {now.strftime('%Y-%m-%d %H:%M')}). Next: {nxt['publish_ist']} — {nxt['filename']}")
        return

    e = due[0]
    video_url = f"{base_url}/{e['filename']}"
    caption = e["caption"][:2150]
    # Support BOTH Instagram API with Instagram Login (no Facebook Page needed; tokens start with IG)
    # and Instagram API with Facebook Login (tokens start with EAA).
    graph_host = "graph.instagram.com" if ig_token.startswith("IG") else "graph.facebook.com"
    print(f"Creating IG Reel container via {graph_host} for {e['filename']} ({e['publish_ist']})...")
    print(f"  video_url: {video_url}")

    # Step 1: Create Reel media container
    create_url = f"https://{graph_host}/{GRAPH_VERSION}/{ig_user}/media"
    res1 = _http_json(
        create_url,
        {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "share_to_feed": True,
            "access_token": ig_token,
        },
    )
    cid = res1["id"]
    print(f"  Container created: {cid}")

    # Step 2: Poll processing status until Meta finishes transcoding (up to 180s)
    status_url = f"https://{graph_host}/{GRAPH_VERSION}/{cid}?fields=status_code,status&access_token={ig_token}"
    for attempt in range(36):
        time.sleep(5)
        st = _http_json(status_url)
        code = st.get("status_code", "")
        print(f"  Status ({attempt + 1}/36): {code}")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram video processing failed: {st}")
    else:
        raise TimeoutError(f"Container {cid} did not finish processing within 180s.")

    # Step 3: Publish Reel
    pub_url = f"https://{graph_host}/{GRAPH_VERSION}/{ig_user}/media_publish"
    res2 = _http_json(pub_url, {"creation_id": cid, "access_token": ig_token})
    media_id = res2["id"]

    e["status"] = "published_instagram"
    e["instagram_media_id"] = media_id
    e["published_at_utc"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(SCHEDULE_PATH, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)

    remaining = sum(1 for item in entries if item.get("status") == "pending")
    print(f"SUCCESS! Published IG Reel {media_id} — {e['filename']} ({remaining} Reels left in queue).")


if __name__ == "__main__":
    main()

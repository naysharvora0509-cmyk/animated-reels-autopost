# Animated Reels Auto-Publisher (2/day IST · Zero Device Activity)

Automatically publishes **41 vertical `9:16` animated Reels** (Weeks 1 & 2: **Dec 28, 2026 → Jan 17, 2027**) on Instagram at **12:30 PM IST** and **7:30 PM IST** every day via **GitHub Actions + Meta Graph API v21.0** — free, cloud-hosted, and requires **zero laptop/phone activity** after setup.

## One-Time Setup (~5 minutes)

1. Make sure your Instagram account is a **Creator or Business** account linked to a **Facebook Page**.
2. Get your free **`IG_USER_ID`** and long-lived **`IG_ACCESS_TOKEN`** from [developers.facebook.com](https://developers.facebook.com) (permissions: `instagram_content_publish`, `instagram_basic`, `pages_show_list`).
3. Open **Settings → Secrets and variables → Actions → New repository secret** in this repo and add these **2 secrets** *(never paste tokens in chat!)*:
   - `IG_USER_ID`
   - `IG_ACCESS_TOKEN`
4. Open the **Actions** tab → click **Auto-Publish Instagram Reels (IST)** → **Run workflow** to verify!

All **41 vertical `.mp4` videos** are already hosted publicly inside this repo's `videos/` folder via GitHub's CDN (`PUBLIC_VIDEO_BASE_URL` is pre-configured).

> **Note:** Long-lived Meta User tokens last ~60 days. To make it never expire, generate a **System User** token in Meta Business Manager when convenient.

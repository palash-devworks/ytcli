# ytcli

A minimal, local YouTube **upload + analytics** CLI for a single channel. Thin
wrapper over the official `google-api-python-client` — no scraping, only the
official YouTube Data API v3 and YouTube Analytics API v2.

Built for the "generate a video, publish it, check how it did" loop. Not an
official Google product.

## What it does

**Upload**

```bash
ytcli upload clip.mp4 -t "My title" -d "Description" \
  --tags "ltx,ai,stopmotion" --privacy unlisted --thumbnail thumb.jpg
# schedule instead of publish now:
ytcli upload clip.mp4 -t "Title" --publish-at 2026-07-10T15:00:00Z
```

**Analytics** (all accept `--start`/`--end` `YYYY-MM-DD`, default last 28 days,
and `--csv PATH` to export instead of printing)

```bash
ytcli overview                       # views, watch time, subs, likes, comments
ytcli videos -n 25                   # per-video stats, top first, with titles
ytcli traffic                        # views by traffic source
ytcli geography --csv geo.csv        # views by country -> CSV
ytcli devices                        # views by device type
ytcli retention --video VIDEO_ID     # audience retention curve for one video
```

## One-time setup

### 1. Install

```bash
cd ytcli
python3 -m venv .venv && source .venv/bin/activate
pip install -e .          # or: pip install -r requirements.txt
```

### 2. Create Google Cloud OAuth credentials

1. Go to the [Google Cloud Console](https://console.cloud.google.com/) and
   create (or pick) a project.
2. **APIs & Services → Library**: enable **YouTube Data API v3** *and*
   **YouTube Analytics API**.
3. **APIs & Services → OAuth consent screen**: configure it, set the user type
   to **External**, and add your own Google account under **Test users**
   (while the app is in "testing" mode only test users can authorize — that's
   fine for personal use and avoids Google's app-verification review).
4. **APIs & Services → Credentials → Create credentials → OAuth client ID**,
   application type **Desktop app**. Download the JSON.
5. Save it here:

   ```bash
   mkdir -p ~/.config/ytcli
   mv ~/Downloads/client_secret_*.json ~/.config/ytcli/client_secret.json
   ```

   (Or point `YTCLI_CLIENT_SECRET` at it.)

### 3. Authorize

```bash
ytcli auth
```

This opens a browser once, you approve, and the refreshable token is cached at
`~/.config/ytcli/token.json`. Later runs are non-interactive.

## Config / environment

| Variable              | Default                          | Purpose                    |
| --------------------- | -------------------------------- | -------------------------- |
| `YTCLI_CLIENT_SECRET` | `~/.config/ytcli/client_secret.json` | OAuth client JSON      |
| `YTCLI_TOKEN`         | `~/.config/ytcli/token.json`     | Cached credentials         |
| `YTCLI_CONFIG_DIR`    | `~/.config/ytcli`                | Base dir for both of above |

## Quota & limits (important)

- The YouTube Data API gives **10,000 units/day per project**. A **video upload
  costs ~1,600 units**, a metadata read ~1 unit. So you get roughly a handful of
  uploads per day on the default quota. Analytics API has its own separate,
  generous quota. Quota resets at midnight Pacific.
- API uploads land as **`private`** unless you pass `--privacy public/unlisted`.
- Analytics data lags real time by ~1–2 days; very recent dates may be empty.

## When to outgrow this

This tool does **simple single uploads**. If you start doing large files,
bulk/batch publishing, or need bulletproof resumable retries, swap the upload
half for the robust, widely used Go tool
[porjo/youtubeuploader](https://github.com/porjo/youtubeuploader) and keep using
`ytcli` for analytics. (porjo uses its own OAuth client/token, separate from
this one.)

## Layout

```
ytcli/
  pyproject.toml
  requirements.txt
  ytcli/
    auth.py        # OAuth flow + API clients
    upload.py      # single-video resumable upload
    analytics.py   # overview / videos / traffic / geography / devices / retention
    cli.py         # argparse entry point
```

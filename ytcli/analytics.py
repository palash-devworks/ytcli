"""Channel analytics via the YouTube Analytics API v2.

Every report function returns ``(headers, rows)`` so the CLI can print a table
or dump a CSV uniformly.
"""

import csv
from datetime import date, timedelta

from .auth import analytics_client, youtube_client


def _default_dates(start, end):
    end = end or date.today().isoformat()
    start = start or (date.today() - timedelta(days=28)).isoformat()
    return start, end


def _query(
    metrics,
    start,
    end,
    dimensions=None,
    sort=None,
    filters=None,
    max_results=None,
    ids="channel==MINE",
):
    ya = analytics_client()
    params = {"ids": ids, "startDate": start, "endDate": end, "metrics": metrics}
    if dimensions:
        params["dimensions"] = dimensions
    if sort:
        params["sort"] = sort
    if filters:
        params["filters"] = filters
    if max_results:
        params["maxResults"] = max_results
    resp = ya.reports().query(**params).execute()
    headers = [c["name"] for c in resp.get("columnHeaders", [])]
    rows = resp.get("rows", [])
    return headers, rows


def overview(start=None, end=None):
    """Channel-wide totals for the date range."""
    start, end = _default_dates(start, end)
    return _query(
        "views,estimatedMinutesWatched,averageViewDuration,"
        "subscribersGained,subscribersLost,likes,comments,shares",
        start,
        end,
    )


def per_video(start=None, end=None, max_results=50):
    """Per-video stats, top videos first, with titles resolved."""
    start, end = _default_dates(start, end)
    headers, rows = _query(
        "views,estimatedMinutesWatched,averageViewDuration,likes,comments",
        start,
        end,
        dimensions="video",
        sort="-views",
        max_results=max_results,
    )
    if rows:
        yt = youtube_client()
        ids = [r[0] for r in rows]
        titles = {}
        for i in range(0, len(ids), 50):
            chunk = ids[i : i + 50]
            resp = yt.videos().list(part="snippet", id=",".join(chunk)).execute()
            for item in resp.get("items", []):
                titles[item["id"]] = item["snippet"]["title"]
        headers = [headers[0], "title"] + headers[1:]
        rows = [[r[0], titles.get(r[0], "")] + r[1:] for r in rows]
    return headers, rows


def traffic(start=None, end=None):
    """Views broken down by traffic source type."""
    start, end = _default_dates(start, end)
    return _query(
        "views,estimatedMinutesWatched",
        start,
        end,
        dimensions="insightTrafficSourceType",
        sort="-views",
    )


def geography(start=None, end=None):
    """Views broken down by country."""
    start, end = _default_dates(start, end)
    return _query(
        "views,estimatedMinutesWatched,averageViewDuration",
        start,
        end,
        dimensions="country",
        sort="-views",
    )


def devices(start=None, end=None):
    """Views broken down by device type."""
    start, end = _default_dates(start, end)
    return _query(
        "views,estimatedMinutesWatched",
        start,
        end,
        dimensions="deviceType",
        sort="-views",
    )


def retention(video, start=None, end=None):
    """Audience retention curve for a single video."""
    start, end = _default_dates(start, end)
    return _query(
        "audienceWatchRatio,relativeRetentionPerformance",
        start,
        end,
        dimensions="elapsedVideoTimeRatio",
        filters=f"video=={video}",
    )


def write_output(headers, rows, csv_path=None):
    """Print a padded table, or write CSV if csv_path is given."""
    if csv_path:
        with open(csv_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(rows)
        print(f"Wrote {len(rows)} row(s) to {csv_path}")
        return

    if not headers:
        print("(no data)")
        return

    widths = [len(h) for h in headers]
    for r in rows:
        for i, v in enumerate(r):
            widths[i] = max(widths[i], len(str(v)))
    header_line = "  ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    print(header_line)
    print("-" * len(header_line))
    for r in rows:
        print("  ".join(str(v).ljust(widths[i]) for i, v in enumerate(r)))
    if not rows:
        print("(no data for this range)")

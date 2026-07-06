"""Command-line interface for ytcli."""

import argparse

from . import __version__, analytics as an
from .auth import get_credentials
from .upload import upload_video


def _add_range(parser):
    parser.add_argument("--start", help="Start date YYYY-MM-DD (default: 28 days ago)")
    parser.add_argument("--end", help="End date YYYY-MM-DD (default: today)")
    parser.add_argument("--csv", help="Write results to this CSV file instead of stdout")


def build_parser():
    parser = argparse.ArgumentParser(
        prog="ytcli", description="Minimal YouTube upload + analytics CLI."
    )
    parser.add_argument(
        "--version", action="version", version=f"ytcli {__version__}"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("auth", help="Run the OAuth flow and cache a token")

    up = sub.add_parser("upload", help="Upload a single video")
    up.add_argument("file", help="Path to the video file")
    up.add_argument("-t", "--title", required=True)
    up.add_argument("-d", "--description", default="")
    up.add_argument("--tags", help="Comma-separated tags")
    up.add_argument(
        "--category", default="22", help="Category ID (default 22 = People & Blogs)"
    )
    up.add_argument(
        "--privacy",
        default="private",
        choices=["private", "unlisted", "public"],
    )
    up.add_argument("--thumbnail", help="Path to a thumbnail image (jpg/png)")
    up.add_argument(
        "--publish-at",
        help="ISO 8601 time to schedule publish (kept private until then)",
    )
    up.add_argument("--made-for-kids", action="store_true")

    ov = sub.add_parser("overview", help="Channel overview metrics")
    _add_range(ov)

    vids = sub.add_parser("videos", help="Per-video stats (top videos first)")
    _add_range(vids)
    vids.add_argument("-n", "--max-results", type=int, default=50)

    tr = sub.add_parser("traffic", help="Views by traffic source")
    _add_range(tr)

    geo = sub.add_parser("geography", help="Views by country")
    _add_range(geo)

    dev = sub.add_parser("devices", help="Views by device type")
    _add_range(dev)

    ret = sub.add_parser("retention", help="Audience retention for one video")
    _add_range(ret)
    ret.add_argument("--video", required=True, help="Video ID")

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)

    if args.cmd == "auth":
        get_credentials()
        print("Authenticated. Token cached.")
        return

    if args.cmd == "upload":
        tags = [t.strip() for t in args.tags.split(",")] if args.tags else None
        video_id = upload_video(
            args.file,
            args.title,
            args.description,
            tags,
            args.category,
            args.privacy,
            args.thumbnail,
            args.made_for_kids,
            args.publish_at,
        )
        print(f"Uploaded: https://youtu.be/{video_id}")
        return

    if args.cmd == "overview":
        headers, rows = an.overview(args.start, args.end)
    elif args.cmd == "videos":
        headers, rows = an.per_video(args.start, args.end, args.max_results)
    elif args.cmd == "traffic":
        headers, rows = an.traffic(args.start, args.end)
    elif args.cmd == "geography":
        headers, rows = an.geography(args.start, args.end)
    elif args.cmd == "devices":
        headers, rows = an.devices(args.start, args.end)
    elif args.cmd == "retention":
        headers, rows = an.retention(args.video, args.start, args.end)
    else:  # pragma: no cover - argparse enforces valid commands
        raise SystemExit(f"Unknown command: {args.cmd}")

    an.write_output(headers, rows, args.csv)


if __name__ == "__main__":
    main()

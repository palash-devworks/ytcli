"""Single-video upload via the YouTube Data API (resumable)."""

from pathlib import Path

from googleapiclient.http import MediaFileUpload

from .auth import youtube_client

# 10 MB chunks -> resumable upload with progress reporting.
_CHUNK = 10 * 1024 * 1024


def upload_video(
    file,
    title,
    description="",
    tags=None,
    category="22",
    privacy="private",
    thumbnail=None,
    made_for_kids=False,
    publish_at=None,
):
    """Upload one video and optionally set a thumbnail. Returns the video ID."""
    path = Path(file)
    if not path.exists():
        raise FileNotFoundError(f"Video file not found: {path}")

    yt = youtube_client()

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags or [],
            "categoryId": category,
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": made_for_kids,
        },
    }
    # Scheduling requires the video to stay private until publishAt.
    if publish_at:
        body["status"]["privacyStatus"] = "private"
        body["status"]["publishAt"] = publish_at

    media = MediaFileUpload(str(path), chunksize=_CHUNK, resumable=True)
    request = yt.videos().insert(
        part="snippet,status", body=body, media_body=media
    )

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"  upload progress: {int(status.progress() * 100)}%")

    video_id = response["id"]

    if thumbnail:
        thumb = Path(thumbnail)
        if not thumb.exists():
            raise FileNotFoundError(f"Thumbnail not found: {thumb}")
        yt.thumbnails().set(
            videoId=video_id, media_body=MediaFileUpload(str(thumb))
        ).execute()

    return video_id

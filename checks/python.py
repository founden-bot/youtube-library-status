"""What Python's YouTube libraries bring home from this machine: python checks/python.py found/python-1.json"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import threading
from importlib import import_module
from importlib.metadata import version
from pathlib import Path

VIDEOS = json.loads((Path(__file__).parents[1] / "videos.json").read_text())


class Enough(Exception):
    """200 KB are in: YouTube hands the file over."""


class Begins:
    size = 0

    def write(self, chunk: bytes) -> None:
        self.size += len(chunk)
        if self.size >= 200_000:
            raise Enough


def pytubes(module: str):
    """The line of every guide, and where a video has no file with both, whichever video file is listed."""

    def get(video: str) -> None:
        found = import_module(module).YouTube(f"https://www.youtube.com/watch?v={video}").streams
        stream = found.get_highest_resolution() or found.filter(type="video").order_by("resolution").last()
        stream = getattr(stream, "video_stream", None) or getattr(stream, "video", None) or stream  # pytube's pair, to be merged
        seen = Begins()
        try:
            stream.stream_to_buffer(seen)
        except Enough:
            return
        if not seen.size:
            raise LookupError("an empty file")

    return get


def command(module: str, *options: str):
    """A program that is started. It stops by itself after the first bytes, and calls a few bytes in the file's place finished too."""

    def get(video: str) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            done = subprocess.run([sys.executable, "-m", module, "--test", "--no-progress", *options, "-o", f"{folder}/%(id)s.%(ext)s",
                                   "--", f"https://www.youtube.com/watch?v={video}"],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
            if done.returncode or not any(file.stat().st_size > 5000 for file in Path(folder).iterdir()):
                raise RuntimeError(" ".join(line for line in done.stderr.splitlines() if line.startswith("ERROR")) or "no file")

    return get


def transcript(video: str) -> None:
    from youtube_transcript_api import YouTubeTranscriptApi

    api = YouTubeTranscriptApi()
    first = next(iter(api.list(video)))  # whichever language the video has
    if not len(first.fetch()):
        raise LookupError("no lines")


CHECKS = [
    ("yt-dlp", "yt-dlp", "file", command("yt_dlp", "--no-warnings", "-f", "bv*/b", "-S", "res:360")),
    ("pytube", "pytube", "file", pytubes("pytube")),
    ("pytubefix", "pytubefix", "file", pytubes("pytubefix")),
    ("youtube-dl", "youtube_dl", "file", command("youtube_dl", "-f", "best/bestvideo")),
    ("youtube-transcript-api", "youtube-transcript-api", "transcript", transcript),
]


def main(target: str) -> None:
    rows = []
    for library, package, kind, get in CHECKS:
        answers: dict[str, str] = {}

        def one(video: str) -> None:
            try:
                get(video)
                answers[video] = "arrived"
            except Exception as error:
                answers[video] = f"{type(error).__name__}: {' '.join(str(error).split())[:300]}"

        for video in VIDEOS:  # one after another, as gently as can be
            thread = threading.Thread(target=one, args=(video,), daemon=True)
            thread.start()
            thread.join(100)
            answers.setdefault(video, "no answer in time")
        rows.append({"library": library, "language": "Python", "version": version(package), "kind": kind, "answers": answers})
        print(library, rows[-1]["version"], sum(a == "arrived" for a in answers.values()), "of", len(VIDEOS), json.dumps(answers, ensure_ascii=False), flush=True)
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    Path(target).write_text(json.dumps(rows, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])

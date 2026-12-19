"""YouTube -> plik audio idealny dla AI (MP3, mono, 16 kHz, wyrównana głośność)."""
import glob
import json
import os
import subprocess
import tempfile

DATA = os.environ.get("DATA_DIR", "/data")
AUDIO_DIR = os.path.join(DATA, "audio")
os.makedirs(AUDIO_DIR, exist_ok=True)


def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def download_audio(url: str, entry_id: int) -> dict:
    info = json.loads(run(["yt-dlp", "-J", "--no-playlist", url]))
    tmp = tempfile.mkdtemp()
    run(["yt-dlp", "-f", "bestaudio/best", "--no-playlist", "-o", f"{tmp}/src.%(ext)s", url])
    src = glob.glob(f"{tmp}/src.*")[0]
    # 16 kHz mono = natywny format modeli mowy; 32 kb/s = ~14 MB/h (mieści się w limitach uploadu).
    # highpass usuwa buczenie, loudnorm wyrównuje głośność głosu.
    run(["ffmpeg", "-y", "-i", src, "-vn", "-ac", "1", "-ar", "16000",
         "-af", "highpass=f=80,loudnorm=I=-16:TP=-1.5:LRA=11",
         "-c:a", "libmp3lame", "-b:a", "32k", os.path.join(AUDIO_DIR, f"{entry_id}.mp3")])
    os.remove(src)
    return {"title": info.get("title"), "channel": info.get("channel"),
            "duration": info.get("duration")}

# a-Shell (iPhone): YouTube -> audio dla AI (MP3 mono 16 kHz, wyrównana głośność).
# Instalacja w a-Shell:  pip install yt-dlp
# Użycie:                python3 yt2ai.py "https://youtu.be/..."
# Wynik: ~/Documents/YT-Audio/last.mp3 (+ kopia z tytułem) i wpis w journal.md
import datetime
import os
import re
import sys

import yt_dlp

url = sys.argv[1].strip()
out_dir = os.path.expanduser("~/Documents/YT-Audio")
os.makedirs(out_dir, exist_ok=True)
os.chdir(out_dir)
for f in os.listdir("."):
    if f.startswith(("src.", "last.")):
        os.remove(f)

with yt_dlp.YoutubeDL({"format": "bestaudio/best", "noplaylist": True,
                       "outtmpl": "src.%(ext)s", "quiet": True}) as ydl:
    info = ydl.extract_info(url, download=True)
src = next(f for f in os.listdir(".") if f.startswith("src."))
title = info.get("title") or "audio"
name = re.sub(r"[^\w\- ]+", "", title)[:60].strip() or "audio"

af = '-af "highpass=f=80,loudnorm=I=-16:TP=-1.5:LRA=11"'
base = f'ffmpeg -y -loglevel error -i "{src}" -vn -ac 1 -ar 16000 {af}'
if os.system(f'{base} -c:a libmp3lame -b:a 32k last.mp3') != 0 or not os.path.exists("last.mp3"):
    os.system(f'{base} -c:a aac -b:a 32k last.m4a')  # gdyby ffmpeg nie miał mp3
ext = "mp3" if os.path.exists("last.mp3") else "m4a"
os.system(f'cp "last.{ext}" "{name}.{ext}"')
os.remove(src)

mins = round((info.get("duration") or 0) / 60)
with open("journal.md", "a") as j:
    j.write(f"- {datetime.date.today()} [{title}]({url}) — {info.get('channel', '')}, {mins} min\n")
print(f"OK: {name}.{ext}")

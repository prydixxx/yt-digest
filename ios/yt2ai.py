import datetime, os, re, sys
import yt_dlp
url = (sys.argv[1] if len(sys.argv) > 1 else input(3*chr(62)+chr(32))).strip()
d = os.path.expanduser("~/Documents/YT-Audio")
os.makedirs(d, exist_ok=True)
os.chdir(d)
for f in os.listdir("."):
    if f.startswith(("src.", "last.")):
        os.remove(f)
o = {"format": "bestaudio/best", "noplaylist": True, "outtmpl": "src.%(ext)s"}
print("1/2 Pobieram...")
with yt_dlp.YoutubeDL(o) as y:
    info = y.extract_info(url, download=True)
src = [f for f in os.listdir(".") if f.startswith("src.")][0]
title = info.get("title") or "audio"
name = re.sub(r"[^\w\- ]+", "", title)[:60].strip() or "audio"
print("2/2 Robie MP3 dla AI...")
af = '-af "highpass=f=80,loudnorm=I=-16:TP=-1.5:LRA=11"'
b = f'ffmpeg -nostdin -y -loglevel error -i "{src}" -vn -ac 1 -ar 16000 {af}'
os.system(f"{b} -c:a libmp3lame -b:a 32k last.mp3")
if not os.path.exists("last.mp3"):
    os.system(f"{b} -c:a aac -b:a 32k last.m4a")
ext = "mp3" if os.path.exists("last.mp3") else "m4a"
os.system(f'cp "last.{ext}" "{name}.{ext}"')
os.remove(src)
m = round((info.get("duration") or 0) / 60)
with open("journal.md", "a") as j:
    j.write(f"- {datetime.date.today()} [{title}]({url}) {m} min\n")
print(f"OK: {name}.{ext}")

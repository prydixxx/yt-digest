"""YouTube -> audio (AI-ready) -> transcript (Whisper) -> summary (Claude)."""
import glob
import json
import os
import subprocess
import tempfile

import anthropic
from openai import OpenAI

DATA = os.environ.get("DATA_DIR", "/data")
AUDIO_DIR = os.path.join(DATA, "audio")
os.makedirs(AUDIO_DIR, exist_ok=True)

# Whisper przez API zgodne z OpenAI (domyślnie Groq: szybko i tanio).
stt = OpenAI(
    api_key=os.environ["STT_API_KEY"],
    base_url=os.environ.get("STT_BASE_URL", "https://api.groq.com/openai/v1"),
)
STT_MODEL = os.environ.get("STT_MODEL", "whisper-large-v3")
claude = anthropic.Anthropic()  # ANTHROPIC_API_KEY
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5-5")

# Podpowiedź dla Whispera: słownictwo z gry poprawia rozpoznawanie nazw.
GLOSSARY = os.environ.get(
    "STT_PROMPT",
    "Path of Exile 2, PoE 2, build, skill gem, support gem, spirit, ascendancy, "
    "passive tree, Atlas, waystone, endgame, Deadeye, Invoker, Infernalist, Witchhunter, "
    "Stormweaver, Titan, Warbringer, Blood Mage, Chronomancer, Pathfinder, crafting, "
    "Exalted Orb, Chaos Orb, Divine Orb, Regal Orb, resistances, energy shield, evasion, armour.",
)

SUMMARY_SYSTEM = """Jesteś asystentem gracza. Dostajesz transkrypcję poradnika wideo (często Path of Exile 2).
Napisz po polsku zwięzłe, praktyczne streszczenie w Markdown:
## TL;DR (2-3 zdania)
## Najważniejsze punkty
## Konkretnie: build / skille / supporty / pasywki / ekwipunek / crafting (tylko sekcje, które występują w wideo)
## Kroki do wykonania (lista numerowana, jeśli to poradnik)
## Uwagi i pułapki
Zachowaj oryginalne angielskie nazwy z gry (skille, itemy, waluty). Nie wymyślaj niczego, czego nie ma w transkrypcji."""


def run(cmd):
    subprocess.run(cmd, check=True, capture_output=True)


def download_audio(url: str, entry_id: int) -> tuple[str, dict]:
    """Pobiera audio i zapisuje MP3 16 kHz mono (standard dla modeli mowy, ~21 MB/h)."""
    tmp = tempfile.mkdtemp()
    info = json.loads(subprocess.run(
        ["yt-dlp", "-J", "--no-playlist", url], check=True, capture_output=True, text=True
    ).stdout)
    run(["yt-dlp", "-f", "bestaudio/best", "--no-playlist", "-o", f"{tmp}/src.%(ext)s", url])
    src = glob.glob(f"{tmp}/src.*")[0]
    out = os.path.join(AUDIO_DIR, f"{entry_id}.mp3")
    # highpass usuwa buczenie, loudnorm wyrównuje głośność - czytelniej dla każdego modelu STT.
    run(["ffmpeg", "-y", "-i", src, "-vn", "-ac", "1", "-ar", "16000",
         "-af", "highpass=f=80,loudnorm=I=-16:TP=-1.5:LRA=11",
         "-c:a", "libmp3lame", "-b:a", "48k", out])
    os.remove(src)
    meta = {"title": info.get("title"), "channel": info.get("channel"),
            "duration": info.get("duration")}
    return out, meta


def transcribe(audio_path: str) -> str:
    """Tnie na 10-min kawałki (limit 25 MB API) i transkrybuje; język wykrywany automatycznie."""
    tmp = tempfile.mkdtemp()
    run(["ffmpeg", "-i", audio_path, "-f", "segment", "-segment_time", "600",
         "-c", "copy", f"{tmp}/part%03d.mp3"])
    texts = []
    for part in sorted(glob.glob(f"{tmp}/part*.mp3")):
        with open(part, "rb") as f:
            r = stt.audio.transcriptions.create(model=STT_MODEL, file=f, prompt=GLOSSARY)
        texts.append(r.text.strip())
        os.remove(part)
    return "\n".join(texts)


def summarize(title: str, transcript: str) -> str:
    with claude.beta.messages.stream(
        model=CLAUDE_MODEL,
        max_tokens=16000,
        system=SUMMARY_SYSTEM,
        thinking={"type": "adaptive"},
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{"role": "user", "content": f"Tytuł: {title}\n\nTranskrypcja:\n{transcript}"}],
    ) as stream:
        msg = stream.get_final_message()
    if msg.stop_reason == "refusal":
        return "_Model odmówił streszczenia._"
    return "".join(b.text for b in msg.content if b.type == "text").strip()

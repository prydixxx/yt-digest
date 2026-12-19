# YT Digest

Link YouTube → audio MP3 16 kHz mono z wyrównaną głośnością (gotowe dla dowolnego AI) → „Wyślij audio do AI” (arkusz udostępniania iOS + prompt w schowku) → wklejasz poradnik z czatu do dziennika → eksport do Google Docs. Zero kluczy API.

## iPhone bez serwera (główny sposób)
1. App Store: **a-Shell** (darmowa). W niej: `pip install yt-dlp`, potem `cat > yt2ai.py`, wklej `ios/yt2ai.py` ikonką wklejania, Enter, Ctrl+D.
2. Skróty → nowy skrót „YT→AI”:
   - Ustawienia skrótu: *Pokazuj w arkuszu udostępniania*, typ wejścia: URL
   - **Execute Command** (a-Shell): `python3 yt2ai.py "[Wejście skrótu]"`
   - **Pobierz plik** z folderu: Pliki → a-Shell → `YT-Audio/last.mp3`
   - **Udostępnij** (wynik poprzedniej akcji)
3. YouTube → Udostępnij → YT→AI → wybierz Claude (projekt „PoE poradniki”).
Dziennik linków: `YT-Audio/journal.md`.

## Wariant z serwerem (opcjonalnie)
```
cp .env.example .env   # ustaw APP_TOKEN
docker compose up -d --build
```
Wystaw port 8000 na HTTPS (np. `tailscale serve 8000` albo `cloudflared tunnel --url http://localhost:8000`).
Uruchamiaj na domowym PC/serwerze — YouTube często blokuje pobieranie z IP chmur.

## iPhone
1. Safari → adres serwera → Udostępnij → „Do ekranu początkowego”.
2. Skrót (aplikacja Skróty): „Pokazuj w arkuszu udostępniania” (typ: URL) → akcja „Otwórz URL”: `https://TWOJ-SERWER/?url=[Wejście skrótu]`.
   W YouTube: Udostępnij → YT Digest — wideo trafia do kolejki.

## Google Docs
Wklej `apps_script/Code.gs` w script.google.com, ustaw właściwość `SECRET`, wdróż jako aplikację internetową, URL wpisz do `GDOCS_WEBHOOK_URL`.

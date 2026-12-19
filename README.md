# YT Digest

Link YouTube → audio MP3 16 kHz mono (gotowe dla dowolnego AI) → transkrypcja (Whisper) → streszczenie po polsku (Claude) → dziennik w PWA na iPhonie → eksport do Google Docs.

## Start
```
cp .env.example .env   # uzupełnij klucze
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

# Postare automată TikTok — bani vechi

Repo pentru clipurile create **și postate automat** pe TikTok. Repo-ul
[tiktok-bani-vechi-cloud](https://github.com/bogdanbadita94-sketch/tiktok-bani-vechi-cloud)
rămâne separat, doar pentru clipuri descărcate manual.

- Reguli pentru clipuri: `.agents/skills/tiktok-bani-vechi/SKILL.md` (identice cu repo-ul de bază).
- Randare: `scripts/render_3d.py`; ghearele capsulei: `scripts/fill_claws.py`; încadrare: `scripts/fit_white_edge.py`.
- Clipuri: `videos/<nume>.mp4` + `videos/<nume>-manifest.json`; fotografii-sursă: `assets/<nume>/`.
- Monede deja folosite în repo-ul de bază: `state/monede-folosite.json`; jurnalul postărilor: `state/postari.json`.

## Postare

Publicarea se face prin TikTok Studio, cu un browser automat care rulează în GitHub Actions
(`.github/workflows/publish.yml`, `publish_queue.py`, `publisher.py`). Utilizatorul a acceptat
riscul (automatizarea nu este o metodă oficială TikTok; contul poate fi restricționat).

- Coada: `pachete/queue.json`. La fiecare oră workflow-ul publică cel mult **un** clip scadent.
  Cu `auto=false` se publică doar clipul de test (slot 0); după test reușit se setează
  `auto=true` și `start`, iar restul ies la `interval_hours` (2 ore).
- Evidența: `state/publishing.json` (actualizată de workflow). Un clip rămas în
  `submitting`/`needs_attention` oprește tot până la verificare manuală.
- Sesiunea contului: secretul GitHub `TIKTOK_STORAGE_STATE_BANI_VECHI1867` al acestui repo.
  Se obține cu `scripts/auth_tiktok.py` pe laptop (vezi pașii din repo-ul vechi, `MIGRARE-CONT.md`).
  Nu se comite niciodată în repo.

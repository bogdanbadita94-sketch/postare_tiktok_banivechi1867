# Postare automată TikTok — bani vechi

Repo pentru clipurile create **și postate automat** pe TikTok. Repo-ul
[tiktok-bani-vechi-cloud](https://github.com/bogdanbadita94-sketch/tiktok-bani-vechi-cloud)
rămâne separat, doar pentru clipuri descărcate manual.

- Reguli pentru clipuri: `.agents/skills/tiktok-bani-vechi/SKILL.md` (identice cu repo-ul de bază).
- Randare: `scripts/render_3d.py`; ghearele capsulei: `scripts/fill_claws.py`; încadrare: `scripts/fit_white_edge.py`.
- Clipuri: `videos/<nume>.mp4` + `videos/<nume>-manifest.json`; fotografii-sursă: `assets/<nume>/`.
- Monede deja folosite în repo-ul de bază: `state/monede-folosite.json`; jurnalul postărilor: `state/postari.json`.

## Postare

Doar prin **TikTok Content Posting API** (oficial). Nu se folosește login automat,
cookie-uri de sesiune sau automatizare de browser.

Status: în configurare — aplicația TikTok for Developers nu este încă creată/aprobată,
contul TikTok de destinație nu este încă stabilit. Până la auditul aplicației,
TikTok permite doar postări private (SELF_ONLY).

Secretele (client secret, token-uri) nu se salvează niciodată în acest repo.

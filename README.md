# Retos de IA

Página de retos diarios sobre inteligencia artificial, en español.
"Hacemos fácil lo difícil, con lo más actual de la IA."

- `index.html`: la página (test de nivel, reto del día, rachas, niveles, compartir).
- `retos.json`: el banco de retos. Para cambiar o agregar retos, solo se edita este archivo.
- El progreso de cada persona se guarda en su navegador; no hay servidor ni IA en tiempo real.

Se publica gratis con GitHub Pages desde la rama `main`.

## Panel de métricas
`panel/index.html` (en `/panel/` del sitio) junta métricas de reels y de la página. `scripts/collect.py` las recolecta cada día con GitHub Actions (`.github/workflows/metricas.yml`). Cada conector se activa solo si existen sus secretos: `IG_TOKEN`, `IG_USER_ID` (Instagram) y `CF_API_TOKEN`, `CF_ACCOUNT_ID`, `CF_SITE_TAG` (Cloudflare Web Analytics). Mientras no haya datos reales, el panel muestra datos de ejemplo (`panel/data/demo.csv`).

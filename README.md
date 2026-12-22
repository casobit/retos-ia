# Retos de IA

Página de retos diarios sobre inteligencia artificial, en español.
"Hacemos fácil lo difícil, con lo más actual de la IA."

- `index.html`: la página (test de nivel, reto del día, rachas, niveles, compartir).
- `retos.json`: el banco de retos. Para cambiar o agregar retos, solo se edita este archivo.
- El progreso de cada persona se guarda en su navegador; no hay servidor ni IA en tiempo real.

Se publica gratis con GitHub Pages desde la rama `main`.

## Panel de métricas
`panel/index.html` (en `/panel/` del sitio) junta todas las métricas en una página:
- **Instagram**: lee `publicar/estadisticas.json`, que guarda cada mañana el flujo "Instagram" (`publicar/ig.py`). No hay un segundo recolector de Instagram.
- **Página de retos**: `scripts/collect.py` (flujo "Métricas de la página") guarda las visitas diarias en `panel/data/metrics.csv` si existen los secretos `CF_API_TOKEN`, `CF_ACCOUNT_ID` y `CF_SITE_TAG` (Cloudflare Web Analytics, gratis). Sin ellos no hace nada.
- Sin reels publicados, el panel lo indica. `panel/?demo` muestra cómo se verá con datos de ejemplo (`panel/data/demo.csv`).

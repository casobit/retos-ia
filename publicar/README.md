# Publicación automática en Instagram

- `cuentas.json`: cuentas conectadas (por ahora @casobit). Para sumar otra cuenta se agrega aquí su id.
- `cola.json`: reels por publicar. Cada uno: `id`, `cuenta`, `video` (ruta en este repo, se sirve por GitHub Pages), `texto`, `cuando` (fecha y hora con zona, ej. `2026-12-26T19:00:00-05:00`), `aprobado` (solo se publica si es `true`), `publicado` (lo llena el robot).
- `estadisticas.enc.json`: vistas, alcance, likes, comentarios, guardados y compartidos por día, **cifrado** con el secreto `PANEL_CLAVE` (lo llena el robot cada mañana; sin ese secreto no guarda nada).
- El token va como secreto `IG_TOKEN` del repositorio, nunca en el código.

Probar la conexión sin publicar nada: pestaña **Actions → Instagram → Run workflow → revisar**.

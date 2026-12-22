# Cómo activar la búsqueda de reels virales (una sola vez, gratis)

Necesita dos claves gratis guardadas como secretos del repositorio. Ninguna pide tarjeta.

## 1. Clave de YouTube
1. Entra a https://console.cloud.google.com/apis/library/youtube.googleapis.com con tu cuenta de Google.
   Si te pide elegir un proyecto, usa el mismo de Gemini (o crea uno nuevo).
2. Pulsa **Habilitar**.
3. Entra a https://console.cloud.google.com/apis/credentials → **Crear credenciales** → **Clave de API**. Copia la clave.
4. (Recomendado) En esa clave, **Restricciones de API** → elige solo "YouTube Data API v3" → Guardar.

## 2. Clave de Gemini
Copia tu clave de https://aistudio.google.com/apikey (la misma que ya usas o una nueva).

## 3. Guardarlas en GitHub
1. Entra a https://github.com/sebastianpenaap/retos-ia/settings/secrets/actions → **New repository secret**.
2. Name: `YOUTUBE_API_KEY`, Secret: la clave de YouTube → **Add secret**.
3. Repite con Name: `GEMINI_API_KEY` y la clave de Gemini.

Listo. Cada lunes a las 7 a. m. (Lima) se crea el resumen en la carpeta `virales/`.
Para probarlo ya: https://github.com/sebastianpenaap/retos-ia/actions/workflows/virales.yml → **Run workflow**.

Límites gratis: YouTube da 10.000 unidades al día y esto gasta unas 600 a la semana.
Gemini "mira" 3 videos por semana, muy por debajo del límite gratis.

"""Busca cada semana los Shorts de IA en español con más vistas en YouTube
y deja un resumen con ideas de reels para aprobar (virales/AAAA-MM-DD.md).

Lo corre GitHub Actions (flujo "Reels virales"). Necesita:
  YOUTUBE_API_KEY  clave gratis de la API de datos de YouTube (v3)
  GEMINI_API_KEY   clave gratis de Gemini (opcional: sin ella solo sale la lista)
  IG_TOKEN         (opcional) el mismo token del publicador: revisa las cuentas de
                   virales/cuentas-instagram.json con "Business Discovery", la vía oficial de Meta

Prueba local sin YouTube:  python scripts/virales.py --desde-json videos.json
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "virales"
YT = "https://www.googleapis.com/youtube/v3"
GEMINI = "https://generativelanguage.googleapis.com/v1beta/models"
MODELOS = os.environ.get("GEMINI_MODELOS", "gemini-3.5-flash,gemini-3.5-flash-lite").split(",")

# Búsquedas (cada una gasta 100 de las 10.000 unidades gratis por día).
BUSQUEDAS = [
    "inteligencia artificial",
    "IA",
    "ChatGPT",
    "Gemini Google IA",
    "estafa con IA",
    "herramientas de IA",
]
DIAS = 7
MAX_SEGUNDOS = 180   # Shorts: hasta 3 minutos
TEMA_IA = re.compile(r"(?<![\w])(inteligencia artificial|chat ?gpt|openai|gemini|claude|grok|copilot|deepfakes?|"
                     r"midjourney|nano banana|chatbots?|agentes? de ia)(?![\w])", re.I)
SIGLA_IA = re.compile(r"(?<![\w])(IA|AI|I\.A\.)(?![\w])")  # en mayúsculas: "ia" suelto es otra palabra


def es_de_ia(texto):
    return bool(TEMA_IA.search(texto) or SIGLA_IA.search(texto))


TOP = 15             # cuántos van al resumen
VER = 3              # cuántos "mira" Gemini (video completo)


def get(url, params):
    req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params))
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Error de YouTube ({e.code}): {e.read().decode(errors='replace')[:500]}") from None


def segundos(iso):  # PT1M5S -> 65
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def buscar_youtube(clave):
    desde = (datetime.now(timezone.utc) - timedelta(days=DIAS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    ids = []
    for q in BUSQUEDAS:
        r = get(f"{YT}/search", {
            "key": clave, "part": "id", "type": "video", "q": q, "order": "viewCount",
            "videoDuration": "short", "publishedAfter": desde, "relevanceLanguage": "es",
            "maxResults": 50,
        })
        ids += [i["id"]["videoId"] for i in r.get("items", []) if i["id"].get("videoId")]
    ids = list(dict.fromkeys(ids))
    videos = []
    for i in range(0, len(ids), 50):
        r = get(f"{YT}/videos", {
            "key": clave, "part": "snippet,statistics,contentDetails", "id": ",".join(ids[i:i + 50]),
        })
        for v in r.get("items", []):
            sn, st = v["snippet"], v.get("statistics", {})
            idioma = (sn.get("defaultAudioLanguage") or sn.get("defaultLanguage") or "").lower()
            dur = segundos(v["contentDetails"].get("duration"))
            if idioma and not idioma.startswith("es"):
                continue
            if not dur or dur > MAX_SEGUNDOS:
                continue
            if not es_de_ia(sn["title"] + " " + sn.get("description", "")[:200]):
                continue  # la búsqueda "IA" trae fútbol, perfumes, etc.
            pub = datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
            dias = max((datetime.now(timezone.utc) - pub).total_seconds() / 86400, 0.25)
            vistas = int(st.get("viewCount", 0))
            videos.append({
                "id": v["id"], "titulo": sn["title"], "canal": sn["channelTitle"],
                "publicado": sn["publishedAt"][:10], "segundos": dur, "vistas": vistas,
                "likes": int(st.get("likeCount", 0)), "comentarios": int(st.get("commentCount", 0)),
                "vistas_dia": round(vistas / dias), "descripcion": sn.get("description", "")[:300],
                "url": f"https://www.youtube.com/shorts/{v['id']}",
            })
    videos.sort(key=lambda x: x["vistas"], reverse=True)
    return videos


GRAPH = "https://graph.facebook.com/v25.0"
IG_ID = "17841423025944283"  # @casobit, la cuenta desde la que se consulta


def instagram(token):
    """Últimos reels de cuentas públicas de referencia (cuentas profesionales), con vistas."""
    archivo = SALIDA / "cuentas-instagram.json"
    cuentas = json.loads(archivo.read_text(encoding="utf-8")) if archivo.exists() else []
    desde = datetime.now(timezone.utc) - timedelta(days=30)
    reels, errores = [], []
    for u in cuentas:
        campos = ("business_discovery.username(%s){followers_count,media.limit(25)"
                  "{caption,media_type,permalink,timestamp,like_count,comments_count,view_count}}" % u)
        url = f"{GRAPH}/{IG_ID}?" + urllib.parse.urlencode({"fields": campos, "access_token": token})
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                bd = json.load(r)["business_discovery"]
        except urllib.error.HTTPError as e:
            try:
                msj = json.loads(e.read()).get("error", {}).get("message", "")
            except ValueError:
                msj = ""
            errores.append(f"@{u}: {msj[:150] or e.code}")
            continue
        for m in bd.get("media", {}).get("data", []):
            if m.get("media_type") != "VIDEO":
                continue
            fecha = datetime.fromisoformat(m["timestamp"].replace("+0000", "+00:00"))
            if fecha < desde:
                continue
            reels.append({
                "cuenta": u, "seguidores": bd.get("followers_count", 0), "url": m["permalink"],
                "texto": " ".join((m.get("caption") or "").split())[:90], "publicado": m["timestamp"][:10],
                "vistas": int(m.get("view_count") or 0), "likes": int(m.get("like_count") or 0),
                "comentarios": int(m.get("comments_count") or 0),
            })
    reels.sort(key=lambda x: (x["vistas"], x["likes"]), reverse=True)
    return reels, errores


def gemini(clave, partes):
    cuerpo = json.dumps({
        "contents": [{"parts": partes}],
        "generationConfig": {"mediaResolution": "MEDIA_RESOLUTION_LOW", "temperature": 0.7},
    }).encode()
    ultimo = ""
    for modelo in MODELOS:
        for intento in range(3):
            req = urllib.request.Request(
                f"{GEMINI}/{modelo.strip()}:generateContent", data=cuerpo,
                headers={"Content-Type": "application/json", **({"x-goog-api-key": clave} if clave else {})})
            try:
                with urllib.request.urlopen(req, timeout=240) as r:
                    datos = json.load(r)
                return "".join(p.get("text", "") for p in datos["candidates"][0]["content"]["parts"]).strip()
            except urllib.error.HTTPError as e:
                ultimo = f"{modelo} {e.code}: {e.read().decode(errors='replace')[:200]}"
                if e.code in (429, 500, 503):
                    time.sleep(20 * (intento + 1))
                    continue
                break
            except (urllib.error.URLError, TimeoutError, KeyError) as e:
                ultimo = f"{modelo}: {e}"
    raise RuntimeError(ultimo)


ESTILO = """Somos @casobit: reels en español sobre IA. Lema: "Hacemos fácil lo difícil, con lo más actual de la IA".
Ni básico ni muy técnico. Líneas: lo nuevo, lado oscuro, cómo funciona, úsala hoy, mito o verdad (estafas, secundaria).
Formato aprobado: historia real con emoción y giro, gancho en 2 segundos, plano nuevo cada ~2 s, palabra clave
resaltada, personaje propio "Bit" (robot blanco y naranja), animación por código (sin caras reales ni personajes
con dueño), voz de IA, cierre "Comenta SÍ o NO" + "Mándaselo a…", y siempre termina en un reto para la página de retos."""


def analizar(clave, videos, reels_ig=()):
    vistos = []
    for v in videos[:VER]:
        try:
            txt = gemini(clave, [
                {"file_data": {"file_uri": f"https://www.youtube.com/watch?v={v['id']}"}},
                {"text": "Mira este Short y responde en español, máximo 70 palabras: cuál es el gancho de los "
                         "primeros 2 segundos, cómo está editado (ritmo, texto en pantalla, voz) y por qué crees "
                         "que tuvo tantas vistas."},
            ])
            vistos.append(f"- {v['titulo']}: {txt}")
        except RuntimeError as e:
            print("No se pudo ver un video:", e)
    lista = "\n".join(
        f"{i}. {v['titulo']} | {v['canal']} | {v['vistas']} vistas | {v['segundos']} s | {v['descripcion'][:120]}"
        for i, v in enumerate(videos[:TOP], 1))
    ig = "\n".join(f"- @{r['cuenta']}: {r['texto']} | {r['vistas']} vistas | {r['comentarios']} comentarios"
                   for r in reels_ig[:10])
    if ig:
        lista += "\n\nY los reels con más vistas de cuentas de Instagram que seguimos:\n" + ig
    hechos_f = SALIDA / "ya-hechos.txt"
    hechos = [l for l in hechos_f.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")] \
        if hechos_f.exists() else []
    pedido = f"""{ESTILO}

Temas que YA tienen reel (no los repitas): {"; ".join(hechos) or "ninguno"}.

Estos son los Shorts de IA en español con más vistas de los últimos {DIAS} días:
{lista}

Análisis de los {len(vistos)} primeros (los vio una IA):
{chr(10).join(vistos) or "(no disponible)"}

Escribe en español, en Markdown, sin introducción, con estas dos secciones exactas:
## Qué está funcionando
3 viñetas cortas (temas y formatos que se repiten; si alguno no es en español o no es de IA, ignóralo).
## Ideas de reels para aprobar
5 ideas numeradas para nuestro formato. Cada una en 4 líneas: **título**, "Gancho:" (la primera frase del reel),
"Reto:" (una pregunta o tarea corta para la página de retos, sin enlaces) y "Fuente:" (dónde se verifica el caso).
Solo casos, noticias o datos reales que conozcas bien; si no estás seguro de un dato, no lo uses o escribe
"(verificar)". Nada de clickbait falso ("lo que no quieren que sepas", cifras inventadas). No copies a nadie:
inspírate en el tema o en el formato."""
    return gemini(clave, [{"text": pedido}])


def informe(videos, analisis, nota="", reels_ig=(), errores_ig=()):
    hoy = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=-5))).strftime("%Y-%m-%d")
    filas = "\n".join(
        f"| {i} | [{v['titulo'].replace('|', '/')[:70]}]({v['url']}) | {v['canal'].replace('|', '/')} | "
        f"{v['vistas']:,} | {v['vistas_dia']:,} | {v['segundos']} s |".replace(",", ".")
        for i, v in enumerate(videos[:TOP], 1))
    texto = f"""# Reels virales de IA: semana del {hoy}

Shorts de IA en español con más vistas en YouTube, publicados en los últimos {DIAS} días.
Para aprobar ideas, responde en el chat con sus números (por ejemplo: "aprobadas 1 y 4").
{nota}
{analisis}

## Los más vistos

| # | Video | Canal | Vistas | Vistas por día | Duración |
|---|---|---|---|---|---|
{filas or "| - | Sin resultados esta semana | | | | |"}
"""
    if reels_ig or errores_ig:
        texto += "\n## Instagram: cuentas que seguimos (últimos 30 días)\n\n"
        if reels_ig:
            texto += "| # | Reel | Cuenta | Vistas | Likes | Comentarios |\n|---|---|---|---|---|---|\n"
            texto += "\n".join(
                f"| {i} | [{(r['texto'] or 'reel').replace('|', '/')}]({r['url']}) | @{r['cuenta']} | "
                f"{r['vistas']:,} | {r['likes']:,} | {r['comentarios']:,} |".replace(",", ".")
                for i, r in enumerate(reels_ig[:10], 1)) + "\n"
        if errores_ig:
            texto += "\nNo se pudieron leer: " + "; ".join(errores_ig) + "\n"
    SALIDA.mkdir(exist_ok=True)
    (SALIDA / f"{hoy}.md").write_text(texto, encoding="utf-8")
    (SALIDA / "README.md").write_text(texto
                                      + "\nResúmenes anteriores: ver los archivos de esta carpeta.\n",
                                      encoding="utf-8")
    (SALIDA / "datos").mkdir(exist_ok=True)
    (SALIDA / "datos" / f"{hoy}.json").write_text(json.dumps({"youtube": videos, "instagram": list(reels_ig)}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Listo: virales/{hoy}.md con {min(len(videos), TOP)} videos")


def main():
    nota = ""
    if len(sys.argv) > 2 and sys.argv[1] == "--desde-json":
        videos = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    elif os.environ.get("YOUTUBE_API_KEY"):
        videos = buscar_youtube(os.environ["YOUTUBE_API_KEY"])
    else:
        videos = []
        nota = "\n> Falta la clave de YouTube (secreto YOUTUBE_API_KEY): ver virales/COMO-ACTIVAR.md\n"
    reels_ig, errores_ig = instagram(os.environ["IG_TOKEN"]) if os.environ.get("IG_TOKEN") else ([], [])
    clave_g = os.environ.get("GEMINI_API_KEY", "")
    analisis = ""
    if not (clave_g or os.environ.get("GEMINI_SIN_CLAVE")):
        analisis = "_Sin ideas esta semana: falta la clave de Gemini (secreto GEMINI_API_KEY)._"
    elif videos or reels_ig:
        try:
            analisis = analizar(clave_g, videos, reels_ig)
        except RuntimeError as e:
            print("Gemini no respondió:", str(e)[:120])
            analisis = "_Sin ideas esta semana: Gemini no respondió (se reintenta el próximo lunes)._"
    informe(videos, analisis, nota, reels_ig, errores_ig)

if __name__ == "__main__":
    main()

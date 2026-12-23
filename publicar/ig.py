"""Publica reels en Instagram y guarda estadísticas, con la API oficial de Meta.

Uso (lo corre GitHub Actions):
  python publicar/ig.py revisar       -> solo lee la cuenta, no publica nada
  python publicar/ig.py publicar      -> publica los reels aprobados cuya hora ya llegó
  python publicar/ig.py estadisticas  -> guarda vistas, likes, etc. de cada reel

Necesita el secreto IG_TOKEN (token del usuario del sistema "publicador-bot").
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://graph.facebook.com/" + os.environ.get("GRAPH_VERSION", "v25.0")
AQUI = Path(__file__).parent
CUENTAS = json.loads((AQUI / "cuentas.json").read_text(encoding="utf-8"))
COLA = AQUI / "cola.json"
STATS = AQUI / "estadisticas.enc.json"  # cifrado con PANEL_CLAVE (ver scripts/cifrado.py)
_REPO = os.environ.get("GITHUB_REPOSITORY", "casobit/retos-ia")  # dueño/nombre; sigue al repo si se renombra
PAGINA = os.environ.get("PAGINA") or f"https://{_REPO.split('/')[0].lower()}.github.io/{_REPO.split('/')[1]}/"
TOKEN = os.environ.get("IG_TOKEN", "")


def llamar(metodo, ruta, **params):
    params["access_token"] = TOKEN
    datos = urllib.parse.urlencode(params).encode()
    url = f"{API}/{ruta}"
    if metodo == "GET":
        req = urllib.request.Request(url + "?" + datos.decode())
    else:
        req = urllib.request.Request(url, data=datos, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        cuerpo = e.read().decode(errors="replace")
        raise SystemExit(f"Error de Meta ({e.code}) en {ruta}: {cuerpo}") from None


def revisar():
    for nombre, c in CUENTAS.items():
        r = llamar("GET", c["ig_id"], fields="username,followers_count,media_count")
        print(f"OK {nombre}: @{r['username']} conectada")  # sin cifras: los registros de Actions son públicos
        lim = llamar("GET", f"{c['ig_id']}/content_publishing_limit", fields="quota_usage,config")
        print("   Límite de publicaciones (24 h):", json.dumps(lim.get("data", lim), ensure_ascii=False))


def url_video(item):
    v = item["video"]
    return v if v.startswith("http") else urllib.parse.urljoin(PAGINA, v)


def ya_publicado(ig, texto):
    """Busca entre las últimas publicaciones una con el mismo inicio de texto."""
    inicio = texto.strip()[:80]
    for m in llamar("GET", f"{ig}/media", fields="id,caption,timestamp,permalink", limit=25).get("data", []):
        if (m.get("caption") or "").strip()[:80] == inicio:
            return m
    return None


def publicar():
    cola = json.loads(COLA.read_text(encoding="utf-8"))
    ahora = datetime.now(timezone.utc)
    cambios = False
    for item in cola:
        if item.get("publicado") or not item.get("aprobado"):
            continue
        if datetime.fromisoformat(item["cuando"]) > ahora:
            continue
        ig = CUENTAS[item["cuenta"]]["ig_id"]
        ya = ya_publicado(ig, item["texto"])
        if ya:  # se publicó antes pero no se guardó en la cola: no repetir
            print(f"{item['id']} ya estaba en Instagram (media {ya['id']}); solo se marca.")
            item["publicado"] = {"media_id": ya["id"], "fecha": ya.get("timestamp"), "permalink": ya.get("permalink")}
            cambios = True
            continue
        print(f"Publicando {item['id']} en {item['cuenta']}...")
        cont = llamar("POST", f"{ig}/media", media_type="REELS", video_url=url_video(item),
                      caption=item["texto"], share_to_feed="true")
        for _ in range(60):  # hasta 10 min procesando el video
            time.sleep(10)
            est = llamar("GET", cont["id"], fields="status_code,status")
            if est["status_code"] == "FINISHED":
                break
            if est["status_code"] == "ERROR":
                raise SystemExit(f"Instagram rechazó el video {item['id']}: {est.get('status')}")
        else:
            raise SystemExit(f"El video {item['id']} tardó demasiado en procesarse")
        pub = llamar("POST", f"{ig}/media_publish", creation_id=cont["id"])
        enlace = llamar("GET", pub["id"], fields="permalink").get("permalink")
        item["publicado"] = {"media_id": pub["id"], "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"), "permalink": enlace}
        print(f"  Enlace: {enlace}")
        cambios = True
        print(f"  Publicado: media {pub['id']}")
    if cambios:
        COLA.write_text(json.dumps(cola, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        print("Nada que publicar ahora.")


def estadisticas():
    sys.path.insert(0, str(AQUI.parent / "scripts"))
    import cifrado
    if not cifrado.clave():
        print("Falta el secreto PANEL_CLAVE: no se guardan estadísticas (nunca se guardan sin cifrar).")
        return
    hoy = datetime.now(timezone.utc).date().isoformat()
    datos = cifrado.leer(STATS, {})
    for nombre, c in CUENTAS.items():
        cuenta = llamar("GET", c["ig_id"], fields="username,followers_count")
        medios = llamar("GET", f"{c['ig_id']}/media", fields="id,caption,media_product_type,permalink,timestamp,like_count,comments_count", limit=50)
        reels = []
        for m in medios.get("data", []):
            fila = {k: m.get(k) for k in ("id", "permalink", "timestamp", "like_count", "comments_count")}
            fila["texto"] = (m.get("caption") or "")[:80]
            try:
                ins = llamar("GET", f"{m['id']}/insights", metric="views,reach,saved,shares,total_interactions")
                for x in ins.get("data", []):
                    fila[x["name"]] = x["values"][0]["value"]
            except SystemExit as e:  # un reel recién publicado puede no tener datos aún
                fila["error"] = str(e)[:200]
            reels.append(fila)
        datos.setdefault(nombre, {})[hoy] = {"seguidores": cuenta.get("followers_count"), "reels": reels}
        print(f"{nombre}: estadísticas guardadas (cifradas)")
    cifrado.guardar(STATS, datos)


if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("Falta el secreto IG_TOKEN en GitHub.")
    {"revisar": revisar, "publicar": publicar, "estadisticas": estadisticas}[sys.argv[1]]()

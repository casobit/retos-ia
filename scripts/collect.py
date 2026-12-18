#!/usr/bin/env python3
"""Recolector diario de métricas. Cada conector se activa solo si existen sus claves
(variables de entorno / secretos de GitHub). Si falta una, se omite sin error.
Escribe filas nuevas (formato: date,network,account,content_id,metric,value) en panel/data/metrics.csv."""
import os, json, csv, datetime, urllib.request, urllib.parse

CSV = os.path.join(os.path.dirname(__file__), "..", "panel", "data", "metrics.csv")
HOY = datetime.date.today().isoformat()
FIELDS = ["date", "network", "account", "content_id", "metric", "value"]

def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def instagram():
    """API oficial de Instagram (cuenta profesional). Valores acumulados por reel."""
    tok, uid = os.getenv("IG_TOKEN"), os.getenv("IG_USER_ID")
    if not (tok and uid): return []
    name = os.getenv("IG_ACCOUNT_NAME", "instagram_1")
    q = urllib.parse.urlencode({"fields": "id,timestamp", "limit": 50, "access_token": tok})
    media = get(f"https://graph.facebook.com/v21.0/{uid}/media?{q}")["data"]
    mapa = {"views": "views", "likes": "likes", "comments": "comments", "shares": "shares", "saved": "saves", "reach": "reach"}
    out = []
    for i, m in enumerate(media):
        cid = "ig_" + m["id"]
        for api, nuestro in mapa.items():
            try:
                q = urllib.parse.urlencode({"metric": api, "access_token": tok})
                v = get(f"https://graph.facebook.com/v21.0/{m['id']}/insights?{q}")["data"][0]["values"][0]["value"]
                out.append([HOY, "instagram", name, cid, nuestro, v])
            except Exception:
                pass  # no todas las métricas existen para todos los tipos de publicación
    return out

def cloudflare():
    """Visitas diarias de la página de retos (Cloudflare Web Analytics, gratis)."""
    tok, acc, site = os.getenv("CF_API_TOKEN"), os.getenv("CF_ACCOUNT_ID"), os.getenv("CF_SITE_TAG")
    if not (tok and acc and site): return []
    desde = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
    q = """query($a:String!,$s:String!,$f:Date!,$t:Date!){viewer{accounts(filter:{accountTag:$a}){
      rumPageloadEventsAdaptiveGroups(limit:100,filter:{siteTag:$s,date_geq:$f,date_leq:$t}){count dimensions{date}}}}}"""
    body = json.dumps({"query": q, "variables": {"a": acc, "s": site, "f": desde, "t": HOY}}).encode()
    res = get("https://api.cloudflare.com/client/v4/graphql", body, {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    grupos = res["data"]["viewer"]["accounts"][0]["rumPageloadEventsAdaptiveGroups"]
    return [[g["dimensions"]["date"], "web", "retos", "", "page_visits", g["count"]] for g in grupos]

# Para sumar otra red (YouTube Shorts, TikTok, Zernio...): escribir una función
# que devuelva filas con el mismo formato y agregarla a CONECTORES.
CONECTORES = [instagram, cloudflare]

def main():
    existentes = set()
    if os.path.exists(CSV):
        with open(CSV, newline="") as f:
            existentes = {tuple(r[:5]) for r in list(csv.reader(f))[1:]}
    nuevas = []
    for c in CONECTORES:
        try:
            filas = c()
            print(f"{c.__name__}: {len(filas)} filas")
            nuevas += [r for r in filas if tuple(map(str, r[:5])) not in existentes]
        except Exception as e:
            print(f"{c.__name__}: ERROR {e}")
    with open(CSV, "a", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(nuevas)
    print(f"{len(nuevas)} filas nuevas")

if __name__ == "__main__":
    main()

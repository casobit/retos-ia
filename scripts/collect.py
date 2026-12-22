#!/usr/bin/env python3
"""Recolector diario de métricas de la página de retos.
Las estadísticas de Instagram NO se recolectan aquí: las guarda publicar/ig.py
(flujo "Instagram") en publicar/estadisticas.enc.json (cifradas) y el panel las lee de ahí. Cada conector se activa solo si existen sus claves
(variables de entorno / secretos de GitHub). Si falta una, se omite sin error.
Guarda filas [date, network, account, content_id, metric, value] cifradas en panel/data/web.enc.json."""
import os, sys, json, datetime, urllib.request, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(os.path.dirname(__file__), "..", "panel", "data", "web.enc.json")
HOY = datetime.date.today().isoformat()

def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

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

# Para sumar otra fuente (ventas, YouTube Shorts...): escribir una función que
# devuelva filas con el mismo formato y agregarla a CONECTORES.
CONECTORES = [cloudflare]

def main():
    import cifrado
    if not cifrado.clave():
        print("Falta el secreto PANEL_CLAVE: no se guardan métricas (nunca se guardan sin cifrar).")
        return
    filas = cifrado.leer(DATOS, [])
    existentes = {tuple(map(str, r[:5])) for r in filas}
    nuevas = []
    for c in CONECTORES:
        try:
            res = c()
            nuevas += [r for r in res if tuple(map(str, r[:5])) not in existentes]
            print(f"{c.__name__}: ok")  # sin cifras: los registros de Actions son públicos
        except Exception as e:
            print(f"{c.__name__}: ERROR {type(e).__name__}")
    if nuevas:
        cifrado.guardar(DATOS, filas + nuevas)
    print("Guardado (cifrado)." if nuevas else "Nada nuevo.")


if __name__ == "__main__":
    main()

"""Cifra/descifra los datos del panel con la clave PANEL_CLAVE (secreto de GitHub).
AES-256-GCM con clave derivada por PBKDF2-SHA256; el panel descifra lo mismo en el
navegador (WebCrypto). Sin clave no se guarda nada: nunca se escriben datos sin cifrar."""
import base64, hashlib, json, os
from pathlib import Path

ITER = 600_000


def clave():
    return os.environ.get("PANEL_CLAVE", "")


def _llave(pw, sal):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), sal, ITER, 32)


def leer(ruta, por_defecto):
    """Devuelve los datos descifrados, o por_defecto si el archivo no existe."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    ruta = Path(ruta)
    if not ruta.exists():
        return por_defecto
    s = json.loads(ruta.read_text(encoding="utf-8"))
    b = lambda k: base64.b64decode(s[k])
    try:
        plano = AESGCM(_llave(clave(), b("sal"))).decrypt(b("iv"), b("datos"), None)
    except Exception:
        raise SystemExit(f"No se pudo descifrar {ruta.name}: la clave PANEL_CLAVE cambió o es incorrecta.") from None
    return json.loads(plano)


def guardar(ruta, datos):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    sal, iv = os.urandom(16), os.urandom(12)
    cifrado = AESGCM(_llave(clave(), sal)).encrypt(iv, json.dumps(datos, ensure_ascii=False).encode(), None)
    e = lambda x: base64.b64encode(x).decode()
    out = {"v": 1, "kdf": "PBKDF2-SHA256", "iter": ITER, "sal": e(sal), "iv": e(iv), "datos": e(cifrado)}
    Path(ruta).write_text(json.dumps(out) + "\n", encoding="utf-8")

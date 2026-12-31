"""Comprueba todos los enlaces de la landing: sale 0 solo si todos responden 2xx/3xx.

Uso: python scripts/check-links.py [URL publicada | carpeta local]   (por defecto, https://www.truuser.com/)
Un `#ancla` sin destino o un `href="#"` cuentan como enlace roto. De un `mailto:` se comprueba el buzón esperado.
"""
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlsplit

PAGES = ("", "privacidad.html")
MAILBOXES = {"info@truuser.com"}


def fetch(url):
    """Devuelve (código HTTP o texto del error, cuerpo)."""
    request = urllib.request.Request(url, headers={"User-Agent": "truuser-check-links"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return error.code, ""
    except (urllib.error.URLError, TimeoutError) as error:
        return str(getattr(error, "reason", error)), ""


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "https://www.truuser.com/"
    local = None if base.startswith("http") else Path(base)
    broken, checked, remote = [], 0, {}

    for page in PAGES:
        if local:
            status, body = 200, (local / (page or "index.html")).read_text(encoding="utf-8")
        else:
            status, body = fetch(urljoin(base, page))
        if status != 200:
            broken.append(f"página {page or '/'}: {status}")
            continue
        ids = set(re.findall(r'\sid="([^"]+)"', body))
        for target in sorted(set(re.findall(r'\s(?:href|src)="([^"]*)"', body))):
            checked += 1
            parts = urlsplit(target)
            if parts.scheme == "mailto":
                if parts.path not in MAILBOXES:
                    broken.append(f"{page or '/'}: buzón desconocido {target}")
            elif target.startswith("#"):
                if target[1:] not in ids:
                    broken.append(f"{page or '/'}: ancla sin destino '{target}'")
            elif local and not parts.scheme:
                path = parts.path.removeprefix("./") or "index.html"
                if not (local / path).is_file():
                    broken.append(f"{page or '/'}: no existe {target}")
            else:
                url = target if parts.scheme else urljoin(urljoin(base, page), target)
                if url not in remote:
                    remote[url] = fetch(url)[0]
                if not (isinstance(remote[url], int) and 200 <= remote[url] < 400):
                    broken.append(f"{page or '/'}: {url} -> {remote[url]}")

    for line in broken:
        print(line)
    print(f"{checked} enlaces comprobados, {len(broken)} rotos")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())

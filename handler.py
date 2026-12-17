import base64
import json
import requests
from urllib.parse import urlparse, urljoin

ALLOWED_HOST = "getheli.ru"

def _parse_params(data):
    if isinstance(data, dict):
        return data
    if isinstance(data, str):
        try:
            parsed = json.loads(data)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass
    return {}

def _safe_url(url):
    try:
        p = urlparse(url)
        return (
            p.scheme == "https"
            and p.netloc.lower() == ALLOWED_HOST
        )
    except Exception:
        return False

def handle(data):
    params = _parse_params(data)
    file_url = params.get("file_url", "")
    heli_key = params.get("heli_key", "")

    if not file_url or not heli_key:
        return {
            "status": "error",
            "error": "Missing parameters"
        }

    if not _safe_url(file_url):
        return {
            "status": "error",
            "error": "Invalid Heli URL"
        }

    headers = {
        "Authorization": "Bearer " + heli_key
    }

    try:
        r = requests.get(
            file_url,
            headers=headers,
            timeout=12,
            allow_redirects=False
        )

        if r.status_code in (301, 302, 303, 307, 308):
            loc = urljoin(
                file_url,
                r.headers.get("Location", "")
            )

            if not _safe_url(loc):
                return {
                    "status": "error",
                    "error": "Unsafe redirect"
                }

            r = requests.get(
                loc,
                headers=headers,
                timeout=12,
                allow_redirects=False
            )

        if r.status_code != 200:
            return {
                "status": "error",
                "error": "HTTP " + str(r.status_code)
            }

        content = r.content

        if content.startswith(b"\x89PNG\r\n\x1a\n"):
            filename = "result.png"
        elif content.startswith(b"\xff\xd8\xff"):
            filename = "result.jpg"
        else:
            return {
                "status": "error",
                "error": "Invalid image format"
            }

        return {
            "status": "ok",
            "data": base64.b64encode(content).decode("ascii"),
            "filename": filename,
            "size": len(content)
        }

    except Exception:
        return {
            "status": "error",
            "error": "Download failed"
        }

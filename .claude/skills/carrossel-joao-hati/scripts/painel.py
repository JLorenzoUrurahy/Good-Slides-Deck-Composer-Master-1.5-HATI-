#!/usr/bin/env python3
"""
Painel local de identidade dos perfis (logo, @usuario, fontes, paleta, gerador de imagens).

Uso:
    python painel.py                 # abre em http://127.0.0.1:8765
    python painel.py --port 9000 --no-browser

Grava em perfis/<id>/perfil.json na raiz do repositorio. So escuta em 127.0.0.1.
A auto-deteccao (URL do site ou print) usa detect_brand.py e devolve uma sugestao para conferir.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import re
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand          # noqa: E402
import detect_brand   # noqa: E402

HERE = Path(__file__).resolve().parent
MAX_BODY = 12_000_000
IMG_EXT = {"image/svg+xml": ".svg", "image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}
SERVE_EXT = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg",
             ".jpeg": "image/jpeg", ".webp": "image/webp"}


def decode_data_url(data_url: str) -> tuple[bytes, str]:
    m = re.match(r"^data:([\w/+.-]+);base64,(.+)$", data_url or "", re.S)
    if not m or m.group(1) not in IMG_EXT:
        raise ValueError("Imagem em formato não aceito (use SVG, PNG, JPG ou WebP).")
    return base64.b64decode(m.group(2)), IMG_EXT[m.group(1)]


def save_perfil(payload: dict) -> dict:
    perfil = brand.normalize_perfil(payload.get("perfil") or {})
    if not brand.ID_RE.match(perfil["id"]):
        raise ValueError("Identificador inválido: use letras minúsculas, números e hífen (ex.: joao-instagram).")
    if not perfil["handle"]:
        raise ValueError("Informe o @usuario.")
    d = brand.perfis_dir() / perfil["id"]
    d.mkdir(parents=True, exist_ok=True)

    old = {}
    if (d / "perfil.json").is_file():
        old = json.loads((d / "perfil.json").read_text(encoding="utf-8"))

    for key in ("logo", "avatar"):
        up = payload.get(key)                      # {"dataurl": "..."} quando o usuario sobe arquivo
        if up and up.get("dataurl"):
            raw, ext = decode_data_url(up["dataurl"])
            (d / (key + ext)).write_bytes(raw)
            perfil[key] = key + ext
        elif key == "logo" and payload.get("logo_url"):
            raw, ctype = detect_brand.fetch_bytes(payload["logo_url"])
            ext = IMG_EXT.get(ctype) or Path(urlparse(payload["logo_url"]).path).suffix.lower()
            if ext == ".jpeg":
                ext = ".jpg"
            if ext not in SERVE_EXT:
                raise ValueError("O logo detectado não é SVG, PNG, JPG nem WebP. Envie o arquivo.")
            (d / ("logo" + ext)).write_bytes(raw)
            perfil["logo"] = "logo" + ext
        else:
            perfil[key] = old.get(key, "") if (d / old.get(key, "_")).is_file() else ""

    (d / "perfil.json").write_text(json.dumps(perfil, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return perfil


class Handler(BaseHTTPRequestHandler):
    server_version = "PainelCarrossel/1.0"

    def log_message(self, fmt, *args):  # silencioso
        pass

    def send_json(self, obj, status=200):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def send_file(self, path: Path, ctype: str):
        raw = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        if ctype == "image/svg+xml":
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'")
        self.end_headers()
        self.wfile.write(raw)

    def local_only(self) -> bool:
        host = (self.headers.get("Host") or "").split(":")[0]
        if host not in ("127.0.0.1", "localhost"):
            self.send_json({"erro": "acesso só local"}, 403)
            return False
        return True

    def do_GET(self):
        if not self.local_only():
            return
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            return self.send_file(HERE / "painel.html", "text/html; charset=utf-8")
        if u.path == "/api/perfis":
            return self.send_json({"perfis": brand.list_perfis(), "pares": brand.PARES_DE_FONTES,
                                   "pasta": str(brand.perfis_dir())})
        m = re.fullmatch(r"/perfis/([a-z0-9-]+)/((?:logo|avatar)\.(?:svg|png|jpg|webp))", u.path)
        if m:
            f = brand.perfis_dir() / m.group(1) / m.group(2)
            if f.is_file():
                return self.send_file(f, SERVE_EXT[f.suffix])
        if u.path == "/api/derivar":
            cor = brand.norm_hex(parse_qs(u.query).get("cor", [""])[0])
            if not cor:
                return self.send_json({"erro": "cor inválida"}, 400)
            return self.send_json({"cores": brand.derive_palette(cor)})
        self.send_json({"erro": "não encontrado"}, 404)

    def do_POST(self):
        if not self.local_only():
            return
        origin = self.headers.get("Origin")
        if origin and urlparse(origin).hostname not in ("127.0.0.1", "localhost"):
            return self.send_json({"erro": "origem não permitida"}, 403)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0 or n > MAX_BODY:
                return self.send_json({"erro": "requisição vazia ou grande demais (limite 12 MB)"}, 413)
            payload = json.loads(self.rfile.read(n).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return self.send_json({"erro": "JSON inválido"}, 400)

        try:
            if self.path == "/api/detectar":
                if payload.get("url"):
                    return self.send_json(detect_brand.from_url(str(payload["url"]).strip()))
                if payload.get("imagem"):
                    raw, ext = decode_data_url(payload["imagem"])
                    if ext == ".svg":
                        raise ValueError("Para detectar por print, envie PNG, JPG ou WebP.")
                    return self.send_json(detect_brand.from_image(io.BytesIO(raw)))
                return self.send_json({"erro": "envie a URL do site ou um print"}, 400)
            if self.path == "/api/perfil":
                return self.send_json({"perfil": save_perfil(payload)})
        except Exception as e:  # erro de rede, arquivo ou validacao: volta como mensagem para o painel
            return self.send_json({"erro": str(e) or e.__class__.__name__}, 400)
        self.send_json({"erro": "não encontrado"}, 404)


def main() -> int:
    ap = argparse.ArgumentParser(description="Painel local de identidade dos perfis")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    brand.perfis_dir().mkdir(parents=True, exist_ok=True)
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = "http://127.0.0.1:%d" % args.port
    print("Painel de identidade: %s   (Ctrl+C para sair)" % url)
    print("Perfis em: %s" % brand.perfis_dir())
    if not args.no_browser:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nPainel encerrado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

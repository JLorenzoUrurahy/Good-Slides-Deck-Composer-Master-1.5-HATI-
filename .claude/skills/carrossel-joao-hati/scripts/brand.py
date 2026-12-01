#!/usr/bin/env python3
"""
Identidade de perfil: carga do perfil.json, derivacao de paleta e utilitarios comuns.

Um perfil vive em perfis/<id>/perfil.json na raiz do repositorio, junto do logo e do avatar.
Usado por build_carousel.py, painel.py, detect_brand.py e gerar_imagens.py.
"""

from __future__ import annotations

import base64
import colorsys
import json
import mimetypes
import os
import re
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
ASSETS = SKILL_DIR / "assets"


def repo_root() -> Path:
    """Raiz do repositorio: tres niveis acima de .claude/skills/<skill>/."""
    env = os.environ.get("CARROSSEL_REPO")
    if env:
        return Path(env).resolve()
    try:
        return SKILL_DIR.parents[2]
    except IndexError:
        return Path.cwd()


def perfis_dir() -> Path:
    env = os.environ.get("CARROSSEL_PERFIS")
    return Path(env).resolve() if env else repo_root() / "perfis"


ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

DEFAULT_CORES = {
    "primaria": "#723030",
    "acento": "#9E5555",
    "escura": "#4A1E1E",
    "fundo": "#0A0606",
    "ouro": "#F2C94C",
    "cinza": "#D9D9D9",
}
DEFAULT_FONTES = {"titulo": "Montserrat", "corpo": "Inter"}

PARES_DE_FONTES = [
    ("Tático (padrão HATI)", "Montserrat", "Inter"),
    ("Editorial / premium", "Playfair Display", "DM Sans"),
    ("Moderno / limpo", "Plus Jakarta Sans", "Plus Jakarta Sans"),
    ("Caloroso", "Lora", "Nunito Sans"),
    ("Técnico", "Space Grotesk", "Space Grotesk"),
    ("Expressivo", "Fraunces", "Outfit"),
    ("Clássico", "Libre Baskerville", "Work Sans"),
    ("Arredondado", "Bricolage Grotesque", "Bricolage Grotesque"),
]


# ---------------------------------------------------------------- cores

def norm_hex(value: str) -> str | None:
    if not isinstance(value, str):
        return None
    v = value.strip()
    if re.fullmatch(r"#[0-9a-fA-F]{3}", v):
        v = "#" + "".join(c * 2 for c in v[1:])
    return v.upper() if HEX_RE.match(v) else None


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(rgb) -> str:
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(round(c)))) for c in rgb)


def hls(h: str) -> tuple[float, float, float]:
    r, g, b = (c / 255 for c in hex_to_rgb(h))
    return colorsys.rgb_to_hls(r, g, b)


def from_hls(hh: float, ll: float, ss: float) -> str:
    r, g, b = colorsys.hls_to_rgb(hh % 1.0, max(0, min(1, ll)), max(0, min(1, ss)))
    return rgb_to_hex((r * 255, g * 255, b * 255))


def luminance(h: str) -> float:
    r, g, b = hex_to_rgb(h)
    return 0.299 * r + 0.587 * g + 0.114 * b


def derive_palette(primaria: str) -> dict:
    """Paleta de 6 tokens a partir de uma cor primaria (carrossel sempre em fundo escuro)."""
    p = norm_hex(primaria) or DEFAULT_CORES["primaria"]
    h, l, s = hls(p)
    return {
        "primaria": p,
        "acento": from_hls(h, min(0.72, l + 0.16), s * 0.85),
        "escura": from_hls(h, l * 0.62, s),
        "fundo": from_hls(h, 0.03, min(s, 0.30)),
        "ouro": DEFAULT_CORES["ouro"],
        "cinza": DEFAULT_CORES["cinza"],
    }


def complete_cores(cores: dict | None) -> dict:
    cores = cores or {}
    base = derive_palette(cores.get("primaria") or DEFAULT_CORES["primaria"])
    out = {}
    for k, v in base.items():
        out[k] = norm_hex(cores.get(k, "")) or v
    return out


# ---------------------------------------------------------------- perfil

def normalize_perfil(p: dict) -> dict:
    """Preenche o que falta e limpa o que veio fora do formato."""
    handle = str(p.get("handle", "")).strip().lstrip("@")
    site = str(p.get("site", "")).strip()
    fontes = p.get("fontes") or {}
    out = {
        "id": str(p.get("id", "")).strip().lower(),
        "nome": str(p.get("nome", "")).strip(),
        "handle": handle,
        "site": site,
        "idioma": str(p.get("idioma", "pt-BR")).strip() or "pt-BR",
        "rodape": str(p.get("rodape", "")).strip(),
        "tagline": str(p.get("tagline", "")).strip(),
        "assinatura": str(p.get("assinatura", "")).strip(),
        "cta_fixo": str(p.get("cta_fixo", "")).strip(),
        "logo": str(p.get("logo", "")).strip(),
        "avatar": str(p.get("avatar", "")).strip(),
        "fontes": {
            "titulo": str(fontes.get("titulo") or DEFAULT_FONTES["titulo"]).strip(),
            "corpo": str(fontes.get("corpo") or DEFAULT_FONTES["corpo"]).strip(),
        },
        "cores": complete_cores(p.get("cores")),
        "gerador_imagens": str(p.get("gerador_imagens", "higgsfield")).strip() or "higgsfield",
    }
    if not out["rodape"]:
        parts = [("@" + handle) if handle else "", re.sub(r"^https?://(www\.)?", "", site).rstrip("/")]
        out["rodape"] = " · ".join(x for x in parts if x)
    if out["gerador_imagens"] not in ("higgsfield", "openai", "nenhum"):
        out["gerador_imagens"] = "higgsfield"
    return out


def list_perfis() -> list[dict]:
    d = perfis_dir()
    out = []
    if d.is_dir():
        for f in sorted(d.glob("*/perfil.json")):
            try:
                out.append(normalize_perfil(json.loads(f.read_text(encoding="utf-8"))))
            except (ValueError, OSError):
                continue
    return out


def load_perfil(ref: str | None) -> tuple[dict, Path]:
    """Carrega por id (perfis/<id>/perfil.json) ou por caminho. Devolve (perfil, pasta)."""
    d = perfis_dir()
    if not ref:
        todos = sorted(d.glob("*/perfil.json")) if d.is_dir() else []
        if not todos:
            raise FileNotFoundError("Nenhum perfil em %s. Crie um no painel (scripts/painel.py)." % d)
        path = todos[0]
    else:
        cand = Path(ref)
        if cand.is_file():
            path = cand
        elif (cand / "perfil.json").is_file():
            path = cand / "perfil.json"
        else:
            path = d / ref / "perfil.json"
    if not path.is_file():
        raise FileNotFoundError("Perfil não encontrado: %s" % path)
    perfil = normalize_perfil(json.loads(path.read_text(encoding="utf-8")))
    return perfil, path.parent


# ---------------------------------------------------------------- utilitarios

def data_uri(path: Path) -> str:
    mime = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
    if path.suffix.lower() == ".svg":
        mime = "image/svg+xml"
    return "data:%s;base64,%s" % (mime, base64.b64encode(path.read_bytes()).decode("ascii"))


def google_fonts_href(fontes: dict) -> str:
    fams = []
    for name in dict.fromkeys([fontes["titulo"], fontes["corpo"]]):
        fams.append("family=%s:wght@300;400;500;700;800;900" % name.strip().replace(" ", "+"))
    return "https://fonts.googleapis.com/css2?%s&display=swap" % "&".join(fams)

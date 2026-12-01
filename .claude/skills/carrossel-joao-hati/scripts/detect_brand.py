#!/usr/bin/env python3
"""
Auto-deteccao de identidade a partir da URL de um site ou de um print.

Uso:
    python detect_brand.py --url https://hatidefense.com
    python detect_brand.py --print captura.png
    python detect_brand.py --url https://site.com --json      # so o JSON

Pela URL detecta: nome, @ do Instagram, paleta, fontes e logo.
Pelo print detecta so a paleta (fonte, @ e logo nao saem de pixels; quem le o print e o
Claude, na conversa, e completa o resto).

O resultado e uma SUGESTAO: o painel mostra os campos preenchidos para o usuario conferir.
"""

from __future__ import annotations

import argparse
import colorsys
import json
import re
import sys
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from urllib.parse import urljoin, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand  # noqa: E402

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"
MAX_BYTES = 3_000_000
MAX_CSS_FILES = 6
GENERIC_FONTS = {
    "sans-serif", "serif", "monospace", "system-ui", "ui-sans-serif", "ui-serif", "ui-monospace",
    "cursive", "fantasy", "inherit", "initial", "unset", "arial", "helvetica", "helvetica neue",
    "segoe ui", "segoe ui emoji", "segoe ui symbol", "apple color emoji", "noto color emoji",
    "roboto", "-apple-system", "blinkmacsystemfont", "times new roman", "times", "georgia",
    "courier new", "courier", "menlo", "monaco", "consolas", "liberation mono", "sfmono-regular",
    "tahoma", "verdana", "noto sans", "emoji", "math", "var", "ui-rounded",
}
IG_SKIP = {"p", "reel", "reels", "explore", "accounts", "stories", "tv", "share", "sharer"}


# ---------------------------------------------------------------- rede

def fetch(url: str) -> tuple[str, str]:
    """Devolve (texto, url_final). So http/https."""
    if urlparse(url).scheme not in ("http", "https"):
        raise ValueError("URL precisa começar com http:// ou https://")
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read(MAX_BYTES)
        charset = resp.headers.get_content_charset() or "utf-8"
        return raw.decode(charset, errors="replace"), resp.geturl()


def fetch_bytes(url: str, limit: int = 8_000_000) -> tuple[bytes, str]:
    if urlparse(url).scheme not in ("http", "https"):
        raise ValueError("URL precisa começar com http:// ou https://")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read(limit), (resp.headers.get_content_type() or "")


# ---------------------------------------------------------------- cores

def _hsl_to_hex(h: float, s: float, l: float) -> str:
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360, max(0, min(1, l / 100)), max(0, min(1, s / 100)))
    return brand.rgb_to_hex((r * 255, g * 255, b * 255))


NUM = r"(\d{1,3}(?:\.\d+)?)"


def css_colors(css: str) -> tuple[Counter, dict]:
    """Conta cores do CSS e separa as variaveis nomeadas (--primary, --background...)."""
    counts: Counter = Counter()
    named: dict[str, str] = {}

    for m in re.finditer(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", css):
        h = brand.norm_hex("#" + m.group(1))
        if h:
            counts[h] += 1
    for m in re.finditer(r"rgba?\(\s*%s[\s,]+%s[\s,]+%s" % (NUM, NUM, NUM), css):
        counts[brand.rgb_to_hex([float(x) for x in m.groups()])] += 1
    for m in re.finditer(r"hsla?\(\s*%s(?:deg)?[\s,]+%s%%[\s,]+%s%%" % (NUM, NUM, NUM), css):
        counts[_hsl_to_hex(*[float(x) for x in m.groups()])] += 1

    # variaveis CSS: hex, rgb(), hsl() ou o trio "H S% L%" do shadcn/Tailwind (comum em Lovable e v0)
    for m in re.finditer(r"--([\w-]+)\s*:\s*([^;}]+)", css):
        name, val = m.group(1).lower(), m.group(2).strip()
        col = None
        mm = re.fullmatch(r"%s(?:deg)?\s+%s%%\s+%s%%" % (NUM, NUM, NUM), val)
        if mm:
            col = _hsl_to_hex(*[float(x) for x in mm.groups()])
        elif re.fullmatch(r"#[0-9a-fA-F]{3,6}", val):
            col = brand.norm_hex(val)
        else:
            mm = re.match(r"hsla?\(\s*%s(?:deg)?[\s,]+%s%%[\s,]+%s%%" % (NUM, NUM, NUM), val)
            if mm:
                col = _hsl_to_hex(*[float(x) for x in mm.groups()])
            mm = re.match(r"rgba?\(\s*%s[\s,]+%s[\s,]+%s" % (NUM, NUM, NUM), val)
            if mm:
                col = brand.rgb_to_hex([float(x) for x in mm.groups()])
        if col:
            counts[col] += 2
            named.setdefault(name, col)       # o primeiro vence (em geral o :root)
    return counts, named


def is_brandable(h: str) -> bool:
    _, l, s = brand.hls(h)
    return s >= 0.22 and 0.10 <= l <= 0.78


def pick_palette(counts: Counter, named: dict, theme_color: str | None) -> tuple[dict, list[str]]:
    scores: Counter = Counter()
    for col, n in counts.items():
        if is_brandable(col):
            scores[col] += n
    for name, col in named.items():
        if not is_brandable(col):
            continue
        if re.search(r"(^|-)(primary|brand|main)(-|$)", name) and "foreground" not in name:
            scores[col] += 400
        elif re.search(r"(^|-)(accent|secondary|highlight|ring)(-|$)", name) and "foreground" not in name:
            scores[col] += 60
    if theme_color and is_brandable(theme_color):
        scores[theme_color] += 120

    ranked = [c for c, _ in scores.most_common(12)]
    if not ranked:
        return {}, []
    primaria = ranked[0]
    cores = brand.derive_palette(primaria)

    # acento: variavel nomeada, ou a proxima cor de matiz parecido porem mais clara
    hp, lp, _ = brand.hls(primaria)
    for name, col in named.items():
        if re.search(r"(^|-)(accent|secondary)(-|$)", name) and "foreground" not in name \
                and is_brandable(col) and col != primaria:
            cores["acento"] = col
            break
    else:
        for col in ranked[1:]:
            h, l, _ = brand.hls(col)
            if min(abs(h - hp), 1 - abs(h - hp)) < 0.08 and l > lp + 0.06:
                cores["acento"] = col
                break

    # fundo: so aproveita o do site se ja for escuro (o carrossel e sempre em fundo escuro)
    for name in ("background", "bg", "color-background", "background-color"):
        col = named.get(name)
        if col and brand.luminance(col) < 40:
            cores["fundo"] = col
            break
    return cores, ranked[:8]


# ---------------------------------------------------------------- fontes

def clean_font(name: str) -> str | None:
    n = name.strip().strip("'\"").strip()
    if not n or n.lower() in GENERIC_FONTS or n.startswith("var(") or n.startswith("--") or len(n) > 40:
        return None
    if not re.fullmatch(r"[A-Za-z0-9 _\-]+", n) or re.fullmatch(r"__\w+", n):
        return None
    return re.sub(r"\s+", " ", n.replace("_", " "))


def detect_fonts(html_text: str, css: str) -> tuple[dict, list[str]]:
    google: list[str] = []
    for m in re.finditer(r"fonts\.googleapis\.com/css2?\?([^\"'\s)>]+)", html_text + css):
        for fam in re.findall(r"family=([^&:;\"']+)", m.group(1).replace("&amp;", "&")):
            for one in fam.split("|"):
                f = clean_font(one.replace("+", " ").replace("%20", " "))
                if f and f not in google:
                    google.append(f)

    counts: Counter = Counter()
    for m in re.finditer(r"font-family\s*:\s*([^;}{]+)", css):
        first = clean_font(m.group(1).split(",")[0])
        if first:
            counts[first] += 1

    def rule_font(selector_re: str) -> str | None:
        for m in re.finditer(r"(?:^|(?<=[},]))\s*(?:%s)(?![\w-])[^{}]*\{([^}]*)\}" % selector_re, css):
            mm = re.search(r"font-family\s*:\s*([^;}]+)", m.group(1))
            if mm:
                f = clean_font(mm.group(1).split(",")[0])
                if f:
                    return f
        return None

    def var_font(names: str) -> str | None:
        m = re.search(r"--(?:%s)\s*:\s*([^;}]+)" % names, css)
        return clean_font(m.group(1).split(",")[0]) if m else None

    titulo = var_font("font-heading|font-display|heading-font|font-title") or rule_font(r"h1|h2|\.font-heading|\.font-display")
    corpo = var_font("font-sans|font-body|body-font") or rule_font(r"body|html|:root")
    ranked = google + [f for f, _ in counts.most_common(8) if f not in google]
    if not corpo:
        corpo = ranked[0] if ranked else None
    if not titulo:
        titulo = next((f for f in ranked if f != corpo), corpo)
    fontes = {}
    if titulo:
        fontes["titulo"] = titulo
    if corpo:
        fontes["corpo"] = corpo
    return fontes, ranked[:8]


# ---------------------------------------------------------------- html

def attr(tag: str, name: str) -> str | None:
    m = re.search(r"\b%s\s*=\s*(\"([^\"]*)\"|'([^']*)'|([^\s>]+))" % re.escape(name), tag, re.I)
    if not m:
        return None
    return (m.group(2) or m.group(3) or m.group(4) or "").strip()


def meta(html_text: str, key: str) -> str | None:
    for tag in re.findall(r"<meta\b[^>]*>", html_text, re.I):
        if (attr(tag, "property") or attr(tag, "name") or "").lower() == key.lower():
            return attr(tag, "content")
    return None


def detect_logo(html_text: str, base: str) -> str | None:
    for tag in re.findall(r"<img\b[^>]*>", html_text, re.I):
        blob = " ".join(filter(None, [attr(tag, "src"), attr(tag, "alt"), attr(tag, "class"), attr(tag, "id")]))
        src = attr(tag, "src")
        if src and "logo" in blob.lower() and not src.startswith("data:"):
            return urljoin(base, src)
    links = re.findall(r"<link\b[^>]*>", html_text, re.I)
    for wanted in ("apple-touch-icon", "icon"):
        for tag in links:
            if wanted in (attr(tag, "rel") or "").lower() and attr(tag, "href"):
                return urljoin(base, attr(tag, "href"))
    og = meta(html_text, "og:image")
    return urljoin(base, og) if og else None


def detect_handle(html_text: str) -> str | None:
    for m in re.finditer(r"instagram\.com/([A-Za-z0-9._]{2,30})", html_text):
        h = m.group(1).strip(".")
        if h.lower() not in IG_SKIP:
            return h
    return None


def from_url(url: str) -> dict:
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    avisos: list[str] = []
    html_text, final = fetch(url)

    css = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", html_text, re.S | re.I))
    css += "\n" + "\n".join(re.findall(r"\bstyle\s*=\s*\"([^\"]*)\"", html_text, re.I))
    sheets = []
    for tag in re.findall(r"<link\b[^>]*>", html_text, re.I):
        if "stylesheet" in (attr(tag, "rel") or "").lower() and attr(tag, "href"):
            sheets.append(urljoin(final, attr(tag, "href").replace("&amp;", "&")))
    for href in sheets[:MAX_CSS_FILES]:
        if "fonts.googleapis.com" in href:
            continue
        try:
            css += "\n" + fetch(href)[0]
        except (urllib.error.URLError, ValueError, OSError) as e:
            avisos.append("CSS não lido: %s (%s)" % (href, e))

    counts, named = css_colors(css)
    theme = brand.norm_hex(meta(html_text, "theme-color") or "")
    cores, cand_cores = pick_palette(counts, named, theme)
    fontes, cand_fontes = detect_fonts(html_text, css)

    title = re.search(r"<title[^>]*>(.*?)</title>", html_text, re.S | re.I)
    nome = meta(html_text, "og:site_name") or (re.sub(r"\s+", " ", title.group(1)).strip() if title else "")
    nome = re.split(r"\s+[|–—·-]\s+", nome)[0].strip() if nome else ""

    if not cores:
        avisos.append("Nenhuma cor de marca encontrada no CSS. Tente pelo print.")
    if not fontes:
        avisos.append("Nenhuma fonte identificada; mantido o padrão.")
    handle = detect_handle(html_text)
    if not handle:
        avisos.append("Nenhum link de Instagram no site; preencha o @ à mão.")
    logo = detect_logo(html_text, final)
    if not logo:
        avisos.append("Logo não localizado; envie o arquivo.")

    return {
        "origem": "url", "site": final, "nome": nome, "handle": handle or "",
        "cores": cores, "fontes": fontes, "logo_url": logo or "",
        "candidatos": {"cores": cand_cores, "fontes": cand_fontes}, "avisos": avisos,
    }


# ---------------------------------------------------------------- print

def from_image(path_or_file) -> dict:
    from PIL import Image

    im = Image.open(path_or_file).convert("RGB")
    im.thumbnail((240, 240))
    q = im.quantize(colors=10, method=Image.MEDIANCUT)
    pal = q.getpalette()
    total = im.width * im.height
    found = []
    for count, idx in sorted(q.getcolors(), reverse=True):
        found.append((brand.rgb_to_hex(pal[idx * 3: idx * 3 + 3]), count / total))

    brandable = [(c, share) for c, share in found if is_brandable(c) and share >= 0.01]
    brandable.sort(key=lambda t: brand.hls(t[0])[2] * (t[1] ** 0.5), reverse=True)
    avisos = ["Pelo print só sai a paleta. Confira @, fontes e logo."]
    cores = {}
    if brandable:
        cores = brand.derive_palette(brandable[0][0])
        if len(brandable) > 1:
            cores["acento"] = brandable[1][0]
        dark = [(c, s) for c, s in found if brand.luminance(c) < 40 and s >= 0.15]
        if dark:
            cores["fundo"] = dark[0][0]
    else:
        avisos.append("O print não tem cor saturada o bastante para definir a primária.")
    return {
        "origem": "print", "site": "", "nome": "", "handle": "", "cores": cores, "fontes": {},
        "logo_url": "", "candidatos": {"cores": [c for c, _ in found], "fontes": []}, "avisos": avisos,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Auto-detecção de identidade por URL ou print")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--url")
    g.add_argument("--print", dest="imagem", type=Path)
    ap.add_argument("--json", action="store_true", help="imprime só o JSON")
    args = ap.parse_args()
    try:
        res = from_url(args.url) if args.url else from_image(args.imagem)
    except (urllib.error.URLError, ValueError, OSError) as e:
        print("ERRO: não consegui ler a origem: %s" % e)
        return 1
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    print("Origem : %s %s" % (res["origem"], res["site"]))
    print("Nome   : %s" % (res["nome"] or "-"))
    print("@      : %s" % (res["handle"] or "-"))
    print("Fontes : %s" % (res["fontes"] or "-"))
    print("Logo   : %s" % (res["logo_url"] or "-"))
    for k, v in res["cores"].items():
        print("  %-9s %s" % (k, v))
    print("Outras cores: %s" % ", ".join(res["candidatos"]["cores"]))
    for a in res["avisos"]:
        print("AVISO: %s" % a)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
Prepara placas de fundo em 1080x1350 e garante a luminancia da faixa de texto.

Uso:
    python precompose_bg.py fundos-brutos/ --out fundos/            # placas geradas ou enviadas
    python precompose_bg.py assets/fundos/ --out fundos/ --padrao   # biblioteca padrao: so redimensiona
    python precompose_bg.py placa.png --out fundos/ --logo dir      # logo no canto superior direito
    python precompose_bg.py fundos/ --check                         # so mede, nao grava

Modo normal: corte 4:5 ancorado no topo, tinta da marca (0,07), scrim radial no canto do logo,
scrim do rodape e laco de seguranca de luminancia (ate 6 passadas de 0,90 na faixa de texto).
Saida em JPEG qualidade 86.

Criterio de luminancia, medido na faixa y 55%-92%: media <= 48/255 e pixels claros <= 5%.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat

try:
    import pillow_avif  # noqa: F401
except ImportError:
    pass

W, H = 1080, 1350
BAND = (0.55, 0.92)
MAX_MEAN = 48.0
MAX_BRIGHT_PCT = 5.0
BRIGHT_AT = 160           # luminancia a partir da qual o pixel conta como "claro"
TINT_ALPHA = 0.07
LOGO_SCRIM = (560, 320, 150)   # largura, altura, opacidade maxima (0-255)
FOOT_SCRIM = (0.90, 140)       # inicio (fracao da altura), opacidade maxima
PASS_GAIN, MAX_PASSES = 0.90, 6
EXTS = {".png", ".jpg", ".jpeg", ".webp", ".avif"}


def fit_4x5(im: Image.Image) -> Image.Image:
    """Redimensiona para 1080x1350. Se a proporcao nao for 4:5, corta ancorado no topo."""
    im = im.convert("RGB")
    scale = max(W / im.width, H / im.height)
    im = im.resize((max(W, round(im.width * scale)), max(H, round(im.height * scale))), Image.LANCZOS)
    left = (im.width - W) // 2
    return im.crop((left, 0, left + W, H))          # topo em y=0, nunca pelo centro


def measure(im: Image.Image) -> tuple[float, float]:
    y0, y1 = round(H * BAND[0]), round(H * BAND[1])
    band = im.convert("L").crop((0, y0, W, y1))
    mean = ImageStat.Stat(band).mean[0]
    hist = band.histogram()
    bright = sum(hist[BRIGHT_AT:]) / float(band.width * band.height) * 100
    return mean, bright


def passes(mean: float, bright: float) -> bool:
    return mean <= MAX_MEAN and bright <= MAX_BRIGHT_PCT


def darken(im: Image.Image, mask: Image.Image, opacity: int) -> Image.Image:
    """Escurece 'im' onde a mascara (L) e clara, ate a opacidade dada."""
    alpha = mask.point(lambda v: v * opacity // 255)
    return Image.composite(Image.new("RGB", im.size, (5, 3, 3)), im, alpha)


def logo_scrim(im: Image.Image, corner: str) -> Image.Image:
    sw, sh, op = LOGO_SCRIM
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    cx = 0 if corner == "esq" else W
    d.ellipse((cx - sw, -sh, cx + sw, sh), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(90))
    return darken(im, mask, op)


def foot_scrim(im: Image.Image) -> Image.Image:
    start, op = FOOT_SCRIM
    y0 = round(H * start)
    col = Image.new("L", (1, H), 0)
    for y in range(y0, H):
        col.putpixel((0, y), round(255 * (y - y0) / max(1, H - 1 - y0)))
    return darken(im, col.resize((W, H)), op)


def band_mask() -> Image.Image:
    """Mascara vertical cheia na faixa de texto, com rampa suave acima e abaixo."""
    y0, y1 = H * BAND[0], H * BAND[1]
    feather = 150.0
    col = Image.new("L", (1, H), 0)
    for y in range(H):
        if y0 <= y <= y1:
            v = 1.0
        elif y < y0:
            v = max(0.0, 1 - (y0 - y) / feather)
        else:
            v = max(0.0, 1 - (y - y1) / feather)
        col.putpixel((0, y), round(255 * v))
    return col.resize((W, H))


def safety_loop(im: Image.Image) -> tuple[Image.Image, int]:
    mask = band_mask()
    n = 0
    while n < MAX_PASSES and not passes(*measure(im)):
        dark = im.point(lambda v: int(v * PASS_GAIN))
        im = Image.composite(dark, im, mask)
        n += 1
    return im, n


def process(src: Path, padrao: bool, corner: str, tint: tuple[int, int, int]) -> tuple[Image.Image, int]:
    im = fit_4x5(Image.open(src))
    if padrao:
        return im, 0
    im = Image.blend(im, Image.new("RGB", im.size, tint), TINT_ALPHA)
    im = logo_scrim(im, corner)
    im = foot_scrim(im)
    return safety_loop(im)


def main() -> int:
    ap = argparse.ArgumentParser(description="Pré-composição e QA de luminância das placas de fundo")
    ap.add_argument("src", type=Path, nargs="+", help="imagens ou pastas")
    ap.add_argument("--out", type=Path, help="pasta de saída")
    ap.add_argument("--padrao", action="store_true", help="biblioteca padrão: só redimensiona e mede")
    ap.add_argument("--logo", choices=["esq", "dir"], default="esq", help="canto do logo (scrim)")
    ap.add_argument("--tinta", default="#723030", help="cor da tinta da marca (hex)")
    ap.add_argument("--check", action="store_true", help="só mede as imagens como estão")
    args = ap.parse_args()

    files: list[Path] = []
    for s in args.src:
        if s.is_dir():
            files += sorted(p for p in s.iterdir() if p.suffix.lower() in EXTS)
        elif s.is_file():
            files.append(s)
        else:
            print("Não encontrado: %s" % s)
            return 1
    if not files:
        print("Nenhuma imagem para processar.")
        return 1
    if not args.check and not args.out:
        print("Informe --out (ou use --check).")
        return 1

    h = args.tinta.lstrip("#")
    try:
        tint = (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    except ValueError:
        print("Cor inválida em --tinta: %s" % args.tinta)
        return 1

    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
    failed = 0
    for f in files:
        try:
            if args.check:
                im, n = fit_4x5(Image.open(f)), 0
            else:
                im, n = process(f, args.padrao, args.logo, tint)
        except Exception as e:  # arquivo corrompido ou sem decoder
            print("ERRO %s: %s" % (f.name, e))
            failed += 1
            continue
        mean, bright = measure(im)
        ok = passes(mean, bright)
        failed += 0 if ok else 1
        dest = ""
        if not args.check:
            out = args.out / (f.stem + ".jpg")
            im.save(out, "JPEG", quality=86)
            dest = " -> %s" % out
        print("%s %s  faixa: média %.0f/255 (limite %.0f), claros %.1f%% (limite %.0f%%)%s%s"
              % ("OK   " if ok else "FALHA", f.name, mean, MAX_MEAN, bright, MAX_BRIGHT_PCT,
                 "  [%d passada(s)]" % n if n else "", dest))
    if failed:
        print("\n%d placa(s) fora do critério. Gere outra placa mais escura no centro, ou troque." % failed)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

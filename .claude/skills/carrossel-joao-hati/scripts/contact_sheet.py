#!/usr/bin/env python3
"""
Gera um contact sheet rotulado das imagens de uma pasta.

Nomes de arquivo nunca indicam de forma confiavel o conteudo visual — rode isso antes
de mapear qualquer imagem para slide.

Cada thumb recebe: indice, nome do arquivo, dimensoes e luminancia media
(a luminancia orienta o peso do overlay: quanto mais clara, mais overlay o texto vai exigir).

Uso:
    python contact_sheet.py carrosseis/2026-12-01-tema/fundos --out contact-sheet.png
    python contact_sheet.py ./imgs --cols 4 --thumb 320
"""

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageStat

try:
    import pillow_avif  # noqa: F401  (registra o decoder de AVIF se disponivel)
except ImportError:
    pass

EXTS = {".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif", ".bmp", ".tif", ".tiff"}
LABEL_H = 52
PAD = 12
BG = (18, 12, 12)
FG = (235, 230, 230)
ACCENT = (158, 85, 85)


def load_font(size: int):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
    return ImageFont.load_default()


def mean_luminance(im: Image.Image) -> float:
    small = im.convert("RGB").resize((64, 64)).convert("L")
    return ImageStat.Stat(small).mean[0]


def build(src: Path, out: Path, cols: int, thumb: int) -> int:
    files = sorted(p for p in src.iterdir() if p.suffix.lower() in EXTS)
    if not files:
        print(f"Nenhuma imagem encontrada em {src}")
        return 1

    cells = []
    for i, f in enumerate(files):
        try:
            im = Image.open(f)
            im.load()
        except Exception as e:  # arquivo corrompido ou formato sem decoder
            print(f"AVISO: nao consegui abrir {f.name}: {e}")
            continue
        lum = mean_luminance(im)
        w, h = im.size
        t = im.convert("RGB").copy()
        t.thumbnail((thumb, thumb), Image.LANCZOS)
        cells.append((i, f.name, w, h, lum, t))

    if not cells:
        print("Nenhuma imagem legivel.")
        return 1

    rows = (len(cells) + cols - 1) // cols
    cell_w = thumb + PAD * 2
    cell_h = thumb + LABEL_H + PAD * 2
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), BG)
    draw = ImageDraw.Draw(sheet)
    f_bold = load_font(15)
    f_small = load_font(12)

    for n, (idx, name, w, h, lum, t) in enumerate(cells):
        cx = (n % cols) * cell_w
        cy = (n // cols) * cell_h
        ox = cx + PAD + (thumb - t.width) // 2
        oy = cy + PAD + (thumb - t.height) // 2
        sheet.paste(t, (ox, oy))
        draw.rectangle([ox - 1, oy - 1, ox + t.width, oy + t.height], outline=ACCENT, width=1)

        ty = cy + PAD + thumb + 6
        short = name if len(name) <= 34 else name[:31] + "..."
        draw.text((cx + PAD, ty), f"[{idx}] {short}", font=f_bold, fill=FG)
        draw.text((cx + PAD, ty + 19), f"{w}x{h}  ·  lum {lum:.0f}/255",
                  font=f_small, fill=ACCENT)

    sheet.save(out)
    print(f"Contact sheet: {out}  ({len(cells)} imagens, {cols}x{rows})")
    for idx, name, w, h, lum, _ in cells:
        print(f"  [{idx}] {name}  {w}x{h}  lum {lum:.0f}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path, help="pasta com as imagens")
    ap.add_argument("--out", type=Path, default=Path("contact-sheet.png"))
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--thumb", type=int, default=280)
    args = ap.parse_args()

    if not args.src.is_dir():
        print(f"Pasta nao encontrada: {args.src}")
        return 1
    return build(args.src, args.out, args.cols, args.thumb)


if __name__ == "__main__":
    sys.exit(main())

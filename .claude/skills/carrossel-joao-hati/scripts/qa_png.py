#!/usr/bin/env python3
"""
QA dos PNGs exportados: tamanho 1080x1350 e borda sem o cinza do body (#111111).

Uso:
    python qa_png.py carrosseis/2026-12-01-tema/png

A faixa cinza na borda aparece quando o recorte do export pega o fundo da pagina.
Le as colunas x=0, 1, 1078 e 1079 de cada PNG.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

W, H = 1080, 1350
BODY_GRAY = (17, 17, 17)
COLS = (0, 1, W - 2, W - 1)
TOL = 1
MAX_SHARE = 0.60     # fracao da coluna igual ao cinza do body que caracteriza vazamento


def check(path: Path) -> list[str]:
    problems = []
    with Image.open(path) as im:
        if im.size != (W, H):
            return ["tamanho %dx%d (esperado %dx%d)" % (im.width, im.height, W, H)]
        rgb = im.convert("RGB")
        for x in COLS:
            col = rgb.crop((x, 0, x + 1, H)).getdata()
            hits = sum(1 for px in col if all(abs(px[k] - BODY_GRAY[k]) <= TOL for k in range(3)))
            if hits / H > MAX_SHARE:
                problems.append("coluna x=%d com %.0f%% no cinza do body" % (x, hits / H * 100))
    return problems


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    d = Path(sys.argv[1])
    files = sorted(p for p in d.glob("slide-*.png")) if d.is_dir() else []
    if not files:
        print("Nenhum slide-*.png em %s" % d)
        return 1
    bad = 0
    for f in files:
        problems = check(f)
        bad += 1 if problems else 0
        print("%s %s%s" % ("FALHA" if problems else "OK   ", f.name,
                           "  " + "; ".join(problems) if problems else ""))
    print("\n%d de %d slides aprovados." % (len(files) - bad, len(files)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

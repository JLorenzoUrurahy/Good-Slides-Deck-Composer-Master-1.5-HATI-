#!/usr/bin/env python3
"""
QA de layout e export de cada slide do carrossel em PNG 1080x1350 (4:5).

Uso:
    python export_slides.py carrossel.html --out ./png
    python export_slides.py carrossel.html --out ./png --preview     # grava tambem preview.png
    python export_slides.py carrossel.html --qa-only

O recorte e feito no retangulo do .viewport, nunca no elemento do slide (o translateX do
.track desloca o recorte). Falha de QA bloqueia o export; --skip-qa exporta assim mesmo.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from playwright.async_api import async_playwright

VIEWPORT = {"width": 420, "height": 525}
SCALE = 2.5714            # 420 x 2.5714 = 1080 ; 525 x 2.5714 = 1350
OUT_W, OUT_H = 1080, 1350
FONT_WAIT_MS = 4000
SLIDE_WAIT_MS = 450
SAFE_BOTTOM = 478
SAFE_TOP = 92

HIDE_CHROME = """
() => {
  const css = document.createElement('style');
  css.textContent = `
    html, body { margin:0 !important; padding:0 !important; }
    body { display:block !important; }
    .ig-frame { border-radius:0 !important; }
    .ig-header, .ig-ind, .ig-act, .ig-cap, .nav, .swipe, .prog { display:none !important; }
    .track { transition:none !important; }
  `;
  document.head.appendChild(css);
}
"""

QA_JS = """
([i, safeBottom, safeTop]) => {
  const issues = [];
  const vp = document.querySelector('.viewport').getBoundingClientRect();
  const slide = document.querySelector('#slide-' + i);
  if (!slide) return [{ type: 'slide-ausente' }];
  if (!slide.querySelector('.logo')) issues.push({ type: 'sem-logo' });
  slide.querySelectorAll('.qa').forEach(el => {
    const box = el.getBoundingClientRect();
    const padTop = parseFloat(getComputedStyle(el).paddingTop) || 0;
    const limitTop = Math.max(safeTop, Math.round(box.top - vp.top + padTop));
    let top = Infinity, bottom = -Infinity;
    for (const ch of el.children) {
      const r = ch.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) continue;
      top = Math.min(top, r.top - vp.top);
      bottom = Math.max(bottom, r.bottom - vp.top);
      if (ch.scrollWidth > ch.clientWidth + 1 && !ch.classList.contains('faixa'))
        issues.push({ type: 'overflow-x', el: ch.className || ch.tagName,
                      scroll: ch.scrollWidth, client: ch.clientWidth });
    }
    if (bottom > safeBottom + 0.5)
      issues.push({ type: 'zona-segura-inferior', bottom: Math.round(bottom), limite: safeBottom });
    if (top < limitTop - 0.5)
      issues.push({ type: 'conteudo-alto-demais', top: Math.round(top), limite: limitTop,
                    dica: 'corte texto, reduza a imagem ou divida em dois slides' });
    if (el.scrollWidth > el.clientWidth + 1)
      issues.push({ type: 'overflow-x', el: el.className, scroll: el.scrollWidth, client: el.clientWidth });
  });
  slide.querySelectorAll('p, li').forEach(el => {
    const fs = parseFloat(getComputedStyle(el).fontSize);
    if (fs < 12 && !el.closest('figure')) issues.push({ type: 'fonte-menor-que-12px', px: fs });
  });
  return issues;
}
"""


def contact_sheet(files: list[Path], dest: Path, cols: int = 4, thumb_w: int = 270) -> None:
    from PIL import Image, ImageDraw

    thumb_h = round(thumb_w * OUT_H / OUT_W)
    pad, label = 10, 18
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (thumb_w + pad) + pad, rows * (thumb_h + label + pad) + pad), (17, 17, 17))
    draw = ImageDraw.Draw(sheet)
    for n, f in enumerate(files):
        x = pad + (n % cols) * (thumb_w + pad)
        y = pad + (n // cols) * (thumb_h + label + pad)
        with Image.open(f) as im:
            sheet.paste(im.convert("RGB").resize((thumb_w, thumb_h), Image.LANCZOS), (x, y))
        draw.text((x, y + thumb_h + 3), "slide %02d" % (n + 1), fill=(200, 200, 200))
    sheet.save(dest)


async def run(html_path: Path, out_dir: Path, skip_qa: bool, qa_only: bool, preview: bool) -> int:
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 460, "height": 760}, device_scale_factor=1)
        await page.goto(html_path.resolve().as_uri())
        await page.wait_for_timeout(FONT_WAIT_MS)

        total = await page.evaluate("document.querySelectorAll('.slide').length")
        if not total:
            print("Nenhum .slide encontrado em %s" % html_path)
            await browser.close()
            return 1
        if not await page.evaluate("typeof go === 'function'"):
            print("O HTML não expõe a função global go(i).")
            await browser.close()
            return 1

        # --- QA de layout
        all_issues = []
        for i in range(total):
            await page.evaluate("go(%d)" % i)
            await page.wait_for_timeout(SLIDE_WAIT_MS)
            for it in await page.evaluate(QA_JS, [i, SAFE_BOTTOM, SAFE_TOP]):
                it["slide"] = i + 1
                all_issues.append(it)
        await page.close()

        if all_issues:
            print("QA de layout encontrou problemas:")
            print(json.dumps(all_issues, indent=2, ensure_ascii=False))
            if qa_only or not skip_qa:
                if not qa_only:
                    print("\nCorrija o roteiro/HTML ou rode com --skip-qa.")
                await browser.close()
                return 1
            print("\n--skip-qa ativo, exportando mesmo assim.\n")
        else:
            print("QA de layout: OK (%d slides)" % total)
        if qa_only:
            await browser.close()
            return 0

        # --- Export
        out_dir.mkdir(parents=True, exist_ok=True)
        page = await browser.new_page(viewport=VIEWPORT, device_scale_factor=SCALE)
        await page.goto(html_path.resolve().as_uri())
        await page.wait_for_timeout(FONT_WAIT_MS)
        await page.evaluate(HIDE_CHROME)
        await page.wait_for_timeout(300)

        files = []
        for i in range(total):
            await page.evaluate("go(%d)" % i)
            await page.wait_for_timeout(SLIDE_WAIT_MS)
            r = await page.evaluate(
                "(() => { const r = document.querySelector('.viewport').getBoundingClientRect();"
                " return {x: r.x, y: r.y, width: r.width, height: r.height}; })()")
            dest = out_dir / ("slide-%02d.png" % (i + 1))
            await page.screenshot(path=str(dest), clip=r)
            files.append(dest)
            print("  %s" % dest.name)
        await browser.close()

    # Garante 1080x1350 exatos (o fator 2.5714 pode render 1 px a menos ou a mais).
    from PIL import Image
    for f in files:
        with Image.open(f) as im:
            if im.size != (OUT_W, OUT_H):
                if abs(im.width - OUT_W) > 2 or abs(im.height - OUT_H) > 2:
                    print("ERRO: %s saiu em %dx%d" % (f.name, im.width, im.height))
                    return 1
                im.resize((OUT_W, OUT_H), Image.LANCZOS).save(f)

    if preview:
        dest = out_dir / "preview.png"
        contact_sheet(files, dest)
        print("Preview: %s" % dest)
    print("\n%d slides exportados em %s/ (%dx%d)" % (len(files), out_dir, OUT_W, OUT_H))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="QA de layout e export dos slides em PNG 1080x1350")
    ap.add_argument("html", type=Path)
    ap.add_argument("--out", type=Path, default=Path("./png"))
    ap.add_argument("--skip-qa", action="store_true", help="exporta mesmo com falha de QA")
    ap.add_argument("--qa-only", action="store_true", help="só roda o QA, não exporta")
    ap.add_argument("--preview", action="store_true", help="grava preview.png com todos os slides")
    args = ap.parse_args()
    if not args.html.is_file():
        print("Arquivo não encontrado: %s" % args.html)
        return 1
    return asyncio.run(run(args.html, args.out, args.skip_qa, args.qa_only, args.preview))


if __name__ == "__main__":
    sys.exit(main())

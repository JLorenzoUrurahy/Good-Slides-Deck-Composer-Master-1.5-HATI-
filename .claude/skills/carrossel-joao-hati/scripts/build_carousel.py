#!/usr/bin/env python3
"""
Gera o HTML autocontido do carrossel a partir de um roteiro.json e de um perfil.

Uso:
    python build_carousel.py carrosseis/2026-12-01-tema/roteiro.json
    python build_carousel.py roteiro.json --perfil hati-linkedin --out carrossel.html

Identidade (logo, @, fontes, paleta, rodape) vem do perfil em perfis/<id>/perfil.json.
Caminhos de imagem no roteiro sao relativos ao proprio roteiro.json.
Formato do roteiro: references/slide-system.md. Formatos de imagem: references/formatos-imagem.md.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand  # noqa: E402

TIPOS = {"hero", "conteudo", "leitura", "fontes", "cta"}
FORMATOS = {"card-topo", "faixa", "dupla", "split", "tira"}
OVERLAYS = {"dark", "heavy", "brand", "none"}


def rgba(hex_color: str, alpha: float) -> str:
    r, g, b = brand.hex_to_rgb(hex_color)
    return "rgba(%d,%d,%d,%s)" % (r, g, b, alpha)


def fmt(text: str) -> str:
    """Escapa HTML; **negrito** vira <strong>; quebra simples vira <br>."""
    t = html.escape(str(text or ""), quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    return t.replace("\n", "<br>")


def paragraphs(text: str) -> str:
    blocks = [b.strip() for b in re.split(r"\n\s*\n", str(text or "")) if b.strip()]
    return "".join("<p>%s</p>" % fmt(b) for b in blocks)


class Builder:
    def __init__(self, roteiro: dict, base: Path, perfil: dict, perfil_dir: Path):
        self.r = roteiro
        self.base = base
        self.p = perfil
        self.pdir = perfil_dir
        self.warnings: list[str] = []

    # ---- assets
    def asset(self, rel: str, where: str) -> str:
        path = Path(rel)
        if not path.is_absolute():
            path = self.base / rel
        if not path.is_file():
            raise FileNotFoundError("%s: arquivo não encontrado: %s" % (where, path))
        return brand.data_uri(path)

    def perfil_asset(self, key: str, fallback: str) -> str:
        name = self.p.get(key)
        if name and (self.pdir / name).is_file():
            return brand.data_uri(self.pdir / name)
        fb = brand.ASSETS / fallback
        if name:
            self.warnings.append("perfil: %s '%s' não encontrado, usando %s" % (key, name, fallback))
        return brand.data_uri(fb)

    # ---- blocos
    def image_block(self, img: dict, n: int) -> str:
        f = img["formato"]
        files = img.get("arquivos") or []
        caps = img.get("legendas") or []
        pos = html.escape(img.get("posicao", "center"), quote=True)
        want = {"card-topo": (1, 1), "faixa": (1, 1), "split": (1, 1), "dupla": (2, 2), "tira": (3, 4)}[f]
        if not want[0] <= len(files) <= want[1]:
            raise ValueError("slide %d: formato %s pede %s imagem(ns), vieram %d"
                             % (n, f, want[0] if want[0] == want[1] else "3 ou 4", len(files)))
        uris = [self.asset(x, "slide %d" % n) for x in files]

        def cap(i):
            return fmt(caps[i]) if i < len(caps) and caps[i] else ""

        if f == "card-topo":
            c = '<figcaption>%s</figcaption>' % cap(0) if cap(0) else ""
            return '<figure class="card"><img src="%s" style="object-position:%s" alt="">%s</figure>' % (uris[0], pos, c)
        if f == "faixa":
            c = '<div class="credito">%s</div>' % cap(0) if cap(0) else ""
            return '<div class="faixa"><img src="%s" style="object-position:%s" alt=""></div>%s' % (uris[0], pos, c)
        if f == "split":
            return '<div class="split-img"><img src="%s" style="object-position:%s" alt=""></div>' % (uris[0], pos)
        cls = "dupla" if f == "dupla" else "tira"
        figs = []
        for i, u in enumerate(uris):
            label = cap(i)
            if f == "tira":
                label = "%02d · %s" % (i + 1, label) if label else "%02d" % (i + 1)
            figs.append('<figure><img src="%s" alt="">%s</figure>'
                        % (u, "<figcaption>%s</figcaption>" % label if label else ""))
        return '<div class="%s">%s</div>' % (cls, "".join(figs))

    def text_blocks(self, s: dict, tipo: str, avatar: str) -> tuple[str, str]:
        """Devolve (antes_da_imagem, depois_da_imagem)."""
        head, body = [], []
        if s.get("tag"):
            head.append('<div><span class="tag">%s</span></div>' % fmt(s["tag"]))
        if s.get("titulo"):
            head.append("<{0}>{1}</{0}>".format("h1" if tipo == "hero" else "h2", fmt(s["titulo"])))
        if s.get("texto"):
            body.append('<div class="txt">%s</div>' % paragraphs(s["texto"]))
        itens = s.get("itens") or []
        if itens:
            if tipo == "fontes":
                body.append('<ul class="fontes">%s</ul>' % "".join("<li>%s</li>" % fmt(i) for i in itens))
            elif s.get("numerado"):
                body.append('<ol class="steps">%s</ol>' % "".join(
                    '<li><span class="num">%02d</span><span>%s</span></li>' % (k + 1, fmt(i))
                    for k, i in enumerate(itens)))
            else:
                body.append('<ul class="lista">%s</ul>' % "".join("<li><span>%s</span></li>" % fmt(i) for i in itens))
        if tipo == "leitura":
            sig = self.p.get("assinatura") or self.p.get("nome") or self.p.get("handle")
            inner = "".join(body)
            body = ['<div class="leitura">%s<div class="sig"><img src="%s" alt=""><span>%s</span></div></div>'
                    % (inner, avatar, fmt(sig))]
        if tipo == "cta":
            if self.p.get("tagline"):
                body.append('<div class="tagline">%s</div>' % fmt(self.p["tagline"]))
            if s.get("botao"):
                body.append('<div><span class="btn">%s</span></div>' % fmt(s["botao"]))
        return "".join(head), "".join(body)

    def slide(self, s: dict, i: int, total: int, logo: str, avatar: str, fallback_bg: str) -> str:
        n = i + 1
        tipo = s.get("tipo", "conteudo")
        if tipo not in TIPOS:
            raise ValueError("slide %d: tipo desconhecido '%s'" % (n, tipo))
        if i == total - 1 and tipo != "cta":
            self.warnings.append("slide %d: o último slide normalmente é do tipo cta" % n)

        bg = self.asset(s["fundo"], "slide %d (fundo)" % n) if s.get("fundo") else fallback_bg
        bgpos = html.escape(s.get("posicao_fundo", "center top"), quote=True)
        ov = s.get("overlay", "brand" if tipo in ("leitura", "cta") else "dark")
        if ov not in OVERLAYS:
            raise ValueError("slide %d: overlay desconhecido '%s'" % (n, ov))
        logo_cls = "logo dir" if s.get("logo") == "dir" else "logo"

        img = s.get("imagem")
        fmt_img = None
        if img:
            fmt_img = img.get("formato")
            if fmt_img not in FORMATOS:
                raise ValueError("slide %d: formato de imagem desconhecido '%s'" % (n, fmt_img))
        head, body = self.text_blocks(s, tipo, avatar)

        classes = ["slide", tipo] + (["has-" + fmt_img] if fmt_img else [])
        parts = ['<section class="%s" id="slide-%d" style="background-image:url(\'%s\');background-position:%s">'
                 % (" ".join(classes), i, bg, bgpos)]
        if ov != "none":
            parts.append('<div class="ov overlay-%s"></div>' % ov)
        parts.append('<img class="%s" src="%s" alt="">' % (logo_cls, logo))

        if fmt_img == "split":
            parts.append('<div class="split"><div class="split-txt qa">%s%s</div>%s</div>'
                         % (head, body, self.image_block(img, n)))
        elif fmt_img == "card-topo":
            parts.append(self.image_block(img, n))
            parts.append('<div class="content qa">%s%s</div>' % (head, body))
        elif fmt_img:
            parts.append('<div class="content qa">%s%s%s</div>' % (head, self.image_block(img, n), body))
        else:
            parts.append('<div class="content qa">%s%s</div>' % (head, body))

        parts.append('<div class="foot">%s</div>' % fmt(self.r.get("rodape") or self.p["rodape"]))
        if i < total - 1:
            parts.append('<div class="swipe">&#8250;</div>')
        parts.append('<div class="prog"><div class="prog-fill" style="width:%.2f%%"></div></div>' % (n / total * 100))
        parts.append("</section>")
        return "".join(parts)

    # ---- documento
    def build(self) -> str:
        slides = self.r.get("slides") or []
        if not 2 <= len(slides) <= 20:
            raise ValueError("o roteiro precisa ter entre 2 e 20 slides (tem %d)" % len(slides))
        c = self.p["cores"]
        ft, fb = self.p["fontes"]["titulo"], self.p["fontes"]["corpo"]
        logo = self.perfil_asset("logo", "logo-hati-branca.svg")
        avatar = self.perfil_asset("avatar", "avatar-joao.png")
        fallback_bg = brand.data_uri(brand.ASSETS / "fundo-tatico.png")
        total = len(slides)
        body = "".join(self.slide(s, i, total, logo, avatar, fallback_bg) for i, s in enumerate(slides))
        handle = self.r.get("handle") or self.p["handle"]
        legenda = self.r.get("legenda", "")
        dots = "".join('<span class="dot%s"></span>' % (" on" if i == 0 else "") for i in range(total))

        css = CSS % {
            "primary": c["primaria"], "accent": c["acento"], "dark": c["escura"], "bg": c["fundo"],
            "gold": c["ouro"], "gray": c["cinza"], "ft": ft, "fb": fb,
            "accent35": rgba(c["acento"], .35), "accent30": rgba(c["acento"], .3),
            "gray60": rgba(c["cinza"], .6), "gray70": rgba(c["cinza"], .7),
            "dark34": rgba(c["escura"], .34), "primary22": rgba(c["primaria"], .22),
            "accent14": rgba(c["acento"], .14),
        }
        return TEMPLATE % {
            "lang": html.escape(self.p["idioma"], quote=True),
            "title": html.escape("Carrossel — @%s" % handle),
            "fonts": html.escape(brand.google_fonts_href(self.p["fontes"]), quote=True),
            "css": css, "avatar": avatar, "handle": html.escape(handle),
            "slides": body, "dots": dots, "total": total,
            "caption": fmt(legenda) if legenda else "",
        }


CSS = """
:root{--primary:%(primary)s;--accent:%(accent)s;--dark:%(dark)s;--bg:%(bg)s;--gold:%(gold)s;--gray:%(gray)s;
  --ft:'%(ft)s',sans-serif;--fb:'%(fb)s',sans-serif}
*{margin:0;padding:0;box-sizing:border-box}
html,body{background:#111111}
body{display:flex;justify-content:center;padding:20px;font-family:var(--fb);color:#fff}
.ig-frame{width:420px;background:#000;border-radius:8px;overflow:hidden}
.ig-header{display:flex;align-items:center;gap:10px;padding:10px 12px;font-size:13px;font-weight:500}
.ig-av{width:34px;height:34px;border-radius:50%%;padding:2px;background:linear-gradient(45deg,#f09433,#dc2743,#bc1888);flex:0 0 34px}
.ig-av img{width:100%%;height:100%%;border-radius:50%%;object-fit:cover;border:2px solid #000;display:block}
.viewport{width:420px;height:525px;overflow:hidden;position:relative}
.track{display:flex;transition:transform .35s ease}
.slide{width:420px;height:525px;flex:0 0 420px;position:relative;overflow:hidden;background-color:var(--bg);
  background-size:cover;background-repeat:no-repeat}
.ov{position:absolute;inset:0;z-index:1}
.overlay-dark{background:rgba(5,3,3,.16)}
.overlay-heavy{background:rgba(5,3,3,.24)}
.overlay-brand{background:linear-gradient(165deg,%(dark34)s 0%%,%(primary22)s 50%%,%(accent14)s 100%%)}
.logo{position:absolute;top:26px;left:30px;height:60px;max-width:200px;object-fit:contain;object-position:left center;z-index:4}
.logo.dir{left:auto;right:30px;object-position:right center}
.hero .logo{height:48px}
.cta .logo{height:36px}
.content{position:absolute;inset:0;padding:100px 30px 56px;display:flex;flex-direction:column;
  justify-content:flex-end;gap:12px;z-index:3;min-width:0}
.content>*,.split-txt>*{min-width:0}
h1,h2{font-family:var(--ft);font-weight:800;letter-spacing:-.5px;color:#fff;overflow-wrap:break-word}
h1{font-size:34px;line-height:1.08;font-weight:900}
h2{font-size:28px;line-height:1.14}
p{font-size:14px;line-height:1.55;color:var(--gray)}
.txt{display:flex;flex-direction:column;gap:8px}
strong{color:#fff;font-weight:500}
.tag{font-family:var(--ft);font-weight:700;font-size:10px;letter-spacing:2.5px;text-transform:uppercase;
  color:var(--accent);border:1px solid var(--primary);padding:5px 10px;display:inline-block;background:rgba(5,3,3,.35)}
.lista,.steps,.fontes{list-style:none;display:flex;flex-direction:column;gap:8px}
.lista li{display:flex;gap:10px;font-size:14px;line-height:1.45;color:var(--gray);min-width:0}
.lista li::before{content:"";flex:0 0 6px;height:6px;margin-top:7px;background:var(--accent)}
.lista li span,.steps li span:last-child{min-width:0}
.steps li{display:flex;gap:12px;align-items:baseline;font-size:14px;line-height:1.45;color:var(--gray);min-width:0}
.steps .num{font-family:var(--ft);font-weight:300;font-size:26px;line-height:1;color:var(--accent);flex:0 0 34px}
.fontes li{font-size:12px;line-height:1.45;color:var(--gray);padding-left:10px;border-left:1px solid var(--primary)}
.leitura{border-left:3px solid var(--primary);padding:2px 0 2px 14px;display:flex;flex-direction:column;gap:10px}
.sig{display:flex;align-items:center;gap:8px;font-family:var(--ft);font-weight:700;font-size:10px;
  letter-spacing:1.6px;text-transform:uppercase;color:var(--accent)}
.sig img{width:26px;height:26px;border-radius:50%%;object-fit:cover;border:1px solid var(--primary)}
.tagline{font-family:var(--ft);font-weight:700;font-size:12px;letter-spacing:.4px;color:var(--accent)}
.btn{display:inline-block;font-family:var(--ft);font-weight:800;font-size:12px;letter-spacing:1px;
  text-transform:uppercase;color:#fff;padding:11px 18px;border-radius:4px;
  background:linear-gradient(165deg,var(--dark) 0%%,var(--primary) 50%%,var(--accent) 100%%)}
/* imagens de conteudo */
.card{position:absolute;top:92px;left:30px;right:30px;height:196px;border-radius:6px;overflow:hidden;
  border:1px solid %(accent35)s;box-shadow:0 10px 26px rgba(0,0,0,.6);z-index:3}
.card img{width:100%%;height:100%%;object-fit:cover;display:block}
.card figcaption{position:absolute;left:0;right:0;bottom:0;padding:18px 10px 7px;font-size:9.5px;
  text-transform:uppercase;letter-spacing:1.6px;color:var(--gray);background:linear-gradient(to bottom,transparent,rgba(5,3,3,.9))}
.has-card-topo .content{padding-top:300px}
.has-card-topo h2{font-size:24px}
.has-card-topo h1{font-size:31px}
.faixa{margin:12px -30px 0;height:132px;flex:0 0 132px}
.faixa img{width:100%%;height:100%%;object-fit:cover;display:block}
.credito{font-size:10px;text-transform:uppercase;letter-spacing:1.4px;color:%(gray60)s;margin-top:-6px}
.dupla{display:flex;gap:10px}
.dupla figure,.tira figure{flex:1;min-width:0}
.dupla img{width:100%%;height:150px;object-fit:cover;border-radius:5px;border:1px solid %(accent35)s;display:block}
.dupla figcaption{font-size:9.5px;text-transform:uppercase;letter-spacing:1.8px;color:var(--accent);font-weight:700;margin-top:5px}
.tira{display:flex;gap:8px}
.tira img{width:100%%;height:104px;object-fit:cover;border-radius:4px;border:1px solid %(accent30)s;display:block}
.tira figcaption{font-size:9px;text-transform:uppercase;letter-spacing:1.4px;color:var(--accent);margin-top:5px}
.split{position:absolute;inset:0;display:flex;z-index:3}
.split-txt{flex:1;min-width:0;padding:100px 18px 56px 30px;display:flex;flex-direction:column;justify-content:flex-end;gap:12px}
.split-img{flex:0 0 168px;position:relative}
.split-img img{width:100%%;height:100%%;object-fit:cover;display:block}
.split-img::before{content:"";position:absolute;inset:0;background:linear-gradient(to right,rgba(5,3,3,.95),transparent 42%%)}
.has-split h2{font-size:24px}
.has-split h1{font-size:28px}
.has-split .foot{right:186px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
/* rodape e preview */
.foot{position:absolute;bottom:16px;left:30px;font-size:11px;color:%(gray70)s;z-index:4}
.prog{position:absolute;bottom:0;left:0;right:0;height:3px;background:rgba(255,255,255,.12);z-index:5}
.prog-fill{height:100%%;background:var(--primary)}
.swipe{position:absolute;right:12px;top:50%%;transform:translateY(-50%%);font-size:26px;color:#fff;opacity:.7;z-index:5}
.nav{position:absolute;top:50%%;transform:translateY(-50%%);z-index:9;background:rgba(0,0,0,.45);color:#fff;border:0;
  width:28px;height:28px;border-radius:50%%;cursor:pointer;font-size:16px;line-height:28px}
.nav.prev{left:8px}.nav.next{right:8px}
.ig-ind{display:flex;justify-content:center;gap:4px;padding:10px 0 4px}
.dot{width:6px;height:6px;border-radius:50%%;background:#555}.dot.on{background:#0095f6}
.ig-act{padding:4px 12px;font-size:20px;letter-spacing:10px}
.ig-cap{padding:6px 12px 14px;font-size:13px;line-height:1.45;color:#ddd}
.ig-cap b{color:#fff}
"""

TEMPLATE = """<!DOCTYPE html>
<html lang="%(lang)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%(title)s</title>
<link href="%(fonts)s" rel="stylesheet">
<style>%(css)s</style>
</head>
<body>
<div class="ig-frame">
  <div class="ig-header"><div class="ig-av"><img src="%(avatar)s" alt=""></div><span>%(handle)s</span></div>
  <div class="viewport">
    <div class="track">%(slides)s</div>
    <button class="nav prev" onclick="go(cur-1)">&#8249;</button>
    <button class="nav next" onclick="go(cur+1)">&#8250;</button>
  </div>
  <div class="ig-ind">%(dots)s</div>
  <div class="ig-act">&#9825; &#9993; &#10148;</div>
  <div class="ig-cap"><b>%(handle)s</b> %(caption)s</div>
</div>
<script>
const SLIDES=%(total)d; let cur=0;
function go(i){
  i=Math.max(0,Math.min(SLIDES-1,i)); cur=i;
  document.querySelector('.track').style.transform='translateX('+(-i*420)+'px)';
  document.querySelectorAll('.dot').forEach((d,k)=>d.classList.toggle('on',k===i));
}
document.addEventListener('keydown',e=>{if(e.key==='ArrowRight')go(cur+1);if(e.key==='ArrowLeft')go(cur-1);});
</script>
</body>
</html>
"""


def main() -> int:
    ap = argparse.ArgumentParser(description="Gera o HTML do carrossel a partir do roteiro.json")
    ap.add_argument("roteiro", type=Path)
    ap.add_argument("--out", type=Path, help="HTML de saída (padrão: carrossel.html ao lado do roteiro)")
    ap.add_argument("--perfil", help="id ou caminho do perfil (sobrepõe o campo 'perfil' do roteiro)")
    args = ap.parse_args()

    if not args.roteiro.is_file():
        print("Roteiro não encontrado: %s" % args.roteiro)
        return 1
    try:
        roteiro = json.loads(args.roteiro.read_text(encoding="utf-8"))
        perfil, pdir = brand.load_perfil(args.perfil or roteiro.get("perfil"))
        b = Builder(roteiro, args.roteiro.resolve().parent, perfil, pdir)
        doc = b.build()
    except (ValueError, FileNotFoundError, KeyError) as e:
        print("ERRO: %s" % e)
        return 1
    out = args.out or args.roteiro.with_name("carrossel.html")
    out.write_text(doc, encoding="utf-8")
    for w in b.warnings:
        print("AVISO: %s" % w)
    print("HTML: %s  (%d slides, perfil %s, %.0f KB)"
          % (out, len(roteiro["slides"]), perfil["id"], out.stat().st_size / 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())

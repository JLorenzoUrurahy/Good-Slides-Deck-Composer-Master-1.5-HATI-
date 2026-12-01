#!/usr/bin/env python3
"""
Teste de ponta a ponta, sem rede e sem chave de API.

    python tests/smoke.py

Cobre: pre-composicao e luminancia dos fundos, build com todos os tipos de slide e os cinco
formatos de imagem, QA de layout, export 1080x1350, QA de borda, auto-deteccao (site local e
print), painel (salvar perfil com logo) e o dry-run da geracao de imagens.
Saida em tests/_out/.
"""

from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import sys
import threading
import urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parent.parent
SK = REPO / ".claude/skills/carrossel-joao-hati"
SCRIPTS = SK / "scripts"
OUT = REPO / "tests/_out"
PY = sys.executable
results: list[tuple[str, bool, str]] = []


def run(*args, env=None, ok_codes=(0,)) -> tuple[bool, str]:
    e = dict(os.environ, **(env or {}))
    p = subprocess.run([PY, *map(str, args)], capture_output=True, text=True, env=e, cwd=REPO)
    return p.returncode in ok_codes, (p.stdout + p.stderr).strip()


def record(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print("%s %s" % ("OK   " if ok else "FALHA", name))
    if not ok and detail:
        print("      " + detail.replace("\n", "\n      ")[-1500:])


def synth(path: Path, size, seed: int, bright: bool) -> None:
    """Imagem sintetica com gradiente e formas, para nao depender de fotos reais."""
    w, h = size
    im = Image.new("RGB", size)
    px = im.load()
    for y in range(h):
        for x in range(w):
            base = 150 if bright else 60
            px[x, y] = ((base + x * 90 // w + seed * 17) % 256, (base + y * 80 // h) % 256, (base + seed * 31) % 256)
    d = ImageDraw.Draw(im)
    d.ellipse((w * .55, h * .05, w * .95, h * .35), fill=(240, 200, 90))
    d.rectangle((w * .1, h * .7, w * .9, h * .95), fill=(230, 230, 230) if bright else (90, 70, 70))
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


def main() -> int:
    shutil.rmtree(OUT, ignore_errors=True)
    car = OUT / "carrossel"
    perfis = OUT / "perfis"
    shutil.copytree(REPO / "perfis", perfis)
    env = {"CARROSSEL_PERFIS": str(perfis)}

    # 1. fundos: claros de proposito, para exercitar o laco de luminancia
    for i in range(1, 4):
        synth(car / "fundos-brutos" / ("slide-%02d.png" % i), (1024, 1536), i, bright=True)
    ok, out = run(SCRIPTS / "precompose_bg.py", car / "fundos-brutos", "--out", car / "fundos", ok_codes=(0, 1))
    made = sorted((car / "fundos").glob("*.jpg"))
    sizes_ok = all(Image.open(f).size == (1080, 1350) for f in made)
    record("pré-composição gera 3 fundos 1080x1350", ok and len(made) == 3 and sizes_ok, out)
    ok, out = run(SCRIPTS / "precompose_bg.py", car / "fundos", "--check", ok_codes=(0, 1))
    record("medição de luminância roda (--check)", ok and "faixa:" in out, out)
    ok, out = run(SCRIPTS / "contact_sheet.py", car / "fundos", "--out", car / "contact-fundos.png")
    record("contact sheet dos fundos", ok and (car / "contact-fundos.png").is_file(), out)

    # 2. imagens de conteudo
    synth(car / "img/hero.png", (1536, 1024), 4, False)
    synth(car / "img/larga.png", (1800, 700), 5, False)
    synth(car / "img/vertical.png", (800, 1200), 6, False)
    for i in range(4):
        synth(car / "img" / ("ev%d.png" % i), (900, 700), 7 + i, False)

    roteiro = {
        "perfil": "joao-instagram",
        "legenda": "Legenda de teste.\n\n#teste",
        "slides": [
            {"tipo": "hero", "tag": "C-UAS", "titulo": "Drone barato, defesa cara", "texto": "A conta não fecha.",
             "fundo": "fundos/slide-01.jpg",
             "imagem": {"formato": "card-topo", "arquivos": ["img/hero.png"], "legendas": ["Ilustração"]}},
            {"tipo": "conteudo", "tag": "CONTEXTO", "titulo": "O que aconteceu",
             "texto": "Primeiro parágrafo com **destaque**.\n\nSegundo parágrafo, curto.",
             "itens": ["Ponto um", "Ponto dois"], "fundo": "fundos/slide-02.jpg"},
            {"tipo": "conteudo", "tag": "DADOS", "titulo": "Em três passos", "numerado": True,
             "itens": ["Detectar", "Classificar", "Neutralizar"], "fundo": "fundos/slide-03.jpg", "logo": "dir"},
            {"tipo": "conteudo", "tag": "TERRENO", "titulo": "Imagem em faixa", "texto": "Texto depois da faixa.",
             "imagem": {"formato": "faixa", "arquivos": ["img/larga.png"], "legendas": ["Crédito de teste"]}},
            {"tipo": "conteudo", "tag": "ANTES E DEPOIS", "titulo": "Comparação", "texto": "Duas imagens lado a lado.",
             "imagem": {"formato": "dupla", "arquivos": ["img/ev0.png", "img/ev1.png"], "legendas": ["Antes", "Depois"]}},
            {"tipo": "conteudo", "tag": "PERFIL", "titulo": "Imagem vertical", "texto": "Texto na coluna da esquerda.",
             "imagem": {"formato": "split", "arquivos": ["img/vertical.png"]}},
            {"tipo": "conteudo", "tag": "CRONOLOGIA", "titulo": "Sequência", "texto": "Quatro momentos.",
             "imagem": {"formato": "tira", "arquivos": ["img/ev0.png", "img/ev1.png", "img/ev2.png", "img/ev3.png"],
                        "legendas": ["Alerta", "Rota", "Contato", "Queda"]}},
            {"tipo": "leitura", "tag": "LEITURA OPERACIONAL", "titulo": "O que isso muda",
             "texto": "Análise pessoal, visualmente separada da pesquisa."},
            {"tipo": "fontes", "tag": "FONTES", "titulo": "De onde vem", "itens": ["Fonte A, 2026", "Fonte B, 2026"]},
            {"tipo": "cta", "titulo": "Quer o método completo?", "texto": "Está no livro.", "botao": "Link na bio"},
        ],
    }
    (car / "roteiro.json").write_text(json.dumps(roteiro, ensure_ascii=False, indent=2), encoding="utf-8")

    # 3. build, QA, export
    ok, out = run(SCRIPTS / "build_carousel.py", car / "roteiro.json", env=env)
    html_file = car / "carrossel.html"
    record("build do HTML (10 slides, 5 formatos de imagem)", ok and html_file.is_file(), out)
    if html_file.is_file():
        doc = html_file.read_text(encoding="utf-8")
        record("HTML autocontido (sem imagem externa)", 'src="http' not in doc and "url('http" not in doc)
        record("logo em todos os slides", doc.count('class="logo') == 10)
    ok, out = run(SCRIPTS / "export_slides.py", html_file, "--out", car / "png", "--preview")
    pngs = sorted((car / "png").glob("slide-*.png"))
    record("QA de layout + export de 10 PNGs", ok and len(pngs) == 10, out)
    record("PNGs em 1080x1350", bool(pngs) and all(Image.open(f).size == (1080, 1350) for f in pngs))
    ok, out = run(SCRIPTS / "qa_png.py", car / "png")
    record("QA de borda dos PNGs", ok, out)

    # 3b. o QA precisa reprovar um slide com texto demais
    ruim = json.loads(json.dumps(roteiro))
    ruim["slides"][1]["texto"] = "\n\n".join(["Parágrafo longo de teste que ocupa bastante espaço no slide." * 3] * 8)
    (car / "roteiro-ruim.json").write_text(json.dumps(ruim, ensure_ascii=False), encoding="utf-8")
    run(SCRIPTS / "build_carousel.py", car / "roteiro-ruim.json", "--out", car / "ruim.html", env=env)
    ok, out = run(SCRIPTS / "export_slides.py", car / "ruim.html", "--qa-only", ok_codes=(1,))
    record("QA reprova slide com texto demais", ok and "conteudo-alto-demais" in out, out)

    # 4. perfil com outra identidade
    ok, out = run(SCRIPTS / "build_carousel.py", car / "roteiro.json", "--perfil", "hati-linkedin",
                  "--out", car / "linkedin.html", env=env)
    record("build com outro perfil (hati-linkedin)", ok and "HATI Defense &amp; Security" in (car / "linkedin.html").read_text(encoding="utf-8"), out)

    # 5. auto-deteccao por URL (site local) e por print
    site = OUT / "site"
    site.mkdir(parents=True)
    (site / "index.html").write_text(
        '<html><head><title>Marca Teste | Home</title><meta name="theme-color" content="#1F3A5F">'
        '<link rel="stylesheet" href="app.css">'
        '<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@700&family=DM+Sans&display=swap" rel="stylesheet">'
        '</head><body><img class="site-logo" src="/img/logo.png" alt="Marca">'
        '<a href="https://www.instagram.com/marca.teste/">ig</a></body></html>', encoding="utf-8")
    (site / "app.css").write_text(
        ":root{--background:220 30% 6%;--primary:212 51% 25%;--accent:38 90% 55%;--foreground:0 0% 98%}"
        "body{font-family:'DM Sans',sans-serif;color:#fafafa}h1{font-family:'Space Grotesk',sans-serif}"
        ".a{color:#1f3a5f}.b{background:#fff}", encoding="utf-8")
    synth(site / "img/logo.png", (300, 100), 3, False)
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a, **k):
            pass

    handler = partial(Quiet, directory=str(site))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % srv.server_address[1]
    ok, out = run(SCRIPTS / "detect_brand.py", "--url", base + "/", "--json", env={"no_proxy": "127.0.0.1", "NO_PROXY": "127.0.0.1"})
    det = json.loads(out) if ok else {}
    good = (det.get("handle") == "marca.teste" and det.get("nome") == "Marca Teste"
            and det.get("cores", {}).get("primaria", "").startswith("#1F3")
            and det.get("cores", {}).get("acento") == "#F4A825"
            and det.get("fontes") == {"titulo": "Space Grotesk", "corpo": "DM Sans"}
            and det.get("logo_url", "").endswith("/img/logo.png"))
    record("auto-detecção pela URL (nome, @, cores, fontes, logo)", bool(ok and good), out)

    shot = OUT / "print.png"
    im = Image.new("RGB", (800, 600), (12, 14, 20))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 800, 90), fill=(31, 58, 95))
    d.rectangle((60, 200, 360, 270), fill=(240, 170, 40))
    im.save(shot)
    ok, out = run(SCRIPTS / "detect_brand.py", "--print", shot, "--json")
    det = json.loads(out) if ok else {}
    record("auto-detecção pelo print (paleta)", ok and bool(det.get("cores", {}).get("primaria")), out)

    # 6. painel: sobe, lista, detecta, salva perfil com logo
    port = 8799
    penv = dict(os.environ, **env, no_proxy="127.0.0.1", NO_PROXY="127.0.0.1")
    proc = subprocess.Popen([PY, str(SCRIPTS / "painel.py"), "--port", str(port), "--no-browser"],
                            env=penv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def call(path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=data,
                                     headers={"Content-Type": "application/json"} if data else {})
        try:
            with opener.open(req, timeout=20) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    try:
        import time
        for _ in range(40):
            try:
                st, raw = call("/api/perfis")
                break
            except OSError:
                time.sleep(0.15)
        else:
            raise RuntimeError("painel não subiu")
        lst = json.loads(raw)
        record("painel lista os perfis", st == 200 and len(lst["perfis"]) == 2)
        st, raw = call("/")
        record("painel serve a página", st == 200 and b"Identidade dos perfis" in raw)
        st, raw = call("/api/detectar", {"url": base + "/"})
        d2 = json.loads(raw)
        record("painel: detectar pela URL", st == 200 and d2.get("handle") == "marca.teste", raw.decode()[:400])
        logo_b64 = "data:image/png;base64," + base64.b64encode((site / "img/logo.png").read_bytes()).decode()
        st, raw = call("/api/perfil", {"perfil": {"id": "marca-teste", "nome": "Marca Teste", "handle": "@marca.teste",
                                                  "site": "https://marca.test/", "cores": d2["cores"], "fontes": d2["fontes"],
                                                  "gerador_imagens": "openai"},
                                       "logo": {"dataurl": logo_b64}})
        saved = json.loads(raw).get("perfil", {})
        pj = perfis / "marca-teste/perfil.json"
        record("painel: salvar perfil novo com logo",
               st == 200 and pj.is_file() and (perfis / "marca-teste/logo.png").is_file()
               and saved.get("handle") == "marca.teste" and saved.get("rodape") == "@marca.teste · marca.test",
               raw.decode()[:400])
        st, raw = call("/api/perfil", {"perfil": {"id": "../fora", "handle": "x"}})
        record("painel: recusa identificador inválido", st == 400 and not (OUT / "fora").exists())
        st, raw = call("/api/perfil", {"perfil": {"id": "marca-teste", "nome": "Marca Teste", "handle": "marca.teste",
                                                  "cores": d2["cores"], "fontes": d2["fontes"]},
                                       "logo_url": base + "/img/logo.png"})
        record("painel: baixa o logo detectado ao salvar", st == 200 and json.loads(raw)["perfil"]["logo"] == "logo.png", raw.decode()[:300])
    except Exception as e:  # noqa: BLE001
        record("painel", False, repr(e))
    finally:
        proc.terminate()
        srv.shutdown()

    ok, out = run(SCRIPTS / "build_carousel.py", car / "roteiro.json", "--perfil", "marca-teste",
                  "--out", car / "marca.html", env=env)
    record("build com o perfil criado no painel", ok and "--primary:#1F3" in (car / "marca.html").read_text(encoding="utf-8")
           and "Space Grotesk" in (car / "marca.html").read_text(encoding="utf-8"), out)

    # 7. geracao de imagens: so o dry-run (sem chave, sem rede)
    (car / "imagens.json").write_text(json.dumps({"perfil": "joao-instagram", "imagens": [
        {"arquivo": "img/hero-ia.png", "tipo": "hero", "sujeito": "police drone over a city at night"},
        {"arquivo": "fundos-brutos/slide-09.png", "tipo": "fundo", "sujeito": "radar array on a rooftop"}]}), encoding="utf-8")
    ok, out = run(SCRIPTS / "gerar_imagens.py", car / "imagens.json", "--dry-run", env=env)
    record("geração de imagens: prompts (dry-run)", ok and "1536x1024" in out and "1024x1536" in out and "#723030" in out, out)
    e2 = dict(env, OPENAI_API_KEY="")
    ok, out = run(SCRIPTS / "gerar_imagens.py", car / "imagens.json", env=e2, ok_codes=(1,))
    record("geração de imagens: sem chave, para e avisa", ok and "OPENAI_API_KEY" in out, out)

    bad = [r for r in results if not r[1]]
    print("\n%d de %d verificações passaram." % (len(results) - len(bad), len(results)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

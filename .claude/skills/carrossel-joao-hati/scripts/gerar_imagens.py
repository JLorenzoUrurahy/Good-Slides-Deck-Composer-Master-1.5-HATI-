#!/usr/bin/env python3
"""
Gera fundos de slide e a imagem principal do slide 1 pela API de imagens da OpenAI (GPT).

Uso:
    export OPENAI_API_KEY=sk-...
    python gerar_imagens.py carrosseis/2026-12-01-tema/imagens.json
    python gerar_imagens.py imagens.json --dry-run      # mostra os prompts, nao chama a API

A opcao Higgsfield nao passa por este script: e o Claude que chama o conector MCP
(ver references/geracao-imagens.md). O plano imagens.json e o mesmo para os dois geradores.

imagens.json:
{
  "perfil": "joao-instagram",
  "imagens": [
    {"arquivo": "fundos-brutos/slide-01.png", "tipo": "fundo", "sujeito": "counter-drone radar at night"},
    {"arquivo": "img/hero.png", "tipo": "hero", "sujeito": "police drone over Rio skyline"},
    {"arquivo": "fundos-brutos/slide-03.png", "tipo": "fundo", "prompt": "prompt completo, em ingles"}
  ]
}

"sujeito" entra no modelo de prompt do tipo; "prompt" substitui o modelo inteiro.
Caminhos de "arquivo" sao relativos ao imagens.json. Arquivo que ja existe e pulado (use --refazer).

Variaveis: OPENAI_API_KEY (obrigatoria), OPENAI_IMAGE_MODEL (padrao gpt-image-1),
OPENAI_IMAGE_QUALITY (padrao medium), OPENAI_BASE_URL (padrao https://api.openai.com/v1).
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand  # noqa: E402

SIZES = {"fundo": "1024x1536", "hero": "1536x1024"}

PROMPT_FUNDO = (
    "Dark cinematic editorial background plate, vertical. Near-black base with restrained "
    "{metal} accents and a faint tint of {primaria}. Subject: {sujeito}. "
    "Composition: the subject sits in the upper right and along the bottom edge; the center and the "
    "lower-middle of the frame are clean, dark, low-detail negative space reserved for text. "
    "The top-left corner is dark and empty. Low-key lighting, fine detail only at the edges. "
    "Photorealistic, premium, analytical mood. "
    "No text, no letters, no numbers, no watermark, no logos, no user interface, no people's faces."
)
PROMPT_HERO = (
    "Cinematic editorial photograph, horizontal 3:2, to be cropped to a wide 16:9 card. "
    "Subject: {sujeito}. Subject centered with safe margins on all sides, nothing important near "
    "the edges. Dark, low-key lighting with restrained {metal} highlights and a faint tint of "
    "{primaria}. Photorealistic, premium, analytical mood. "
    "No text, no letters, no numbers, no watermark, no logos, no user interface, "
    "no identifiable real person, no visible faces."
)


def build_prompt(item: dict, perfil: dict) -> str:
    if item.get("prompt"):
        return str(item["prompt"]).strip()
    sujeito = str(item.get("sujeito", "")).strip()
    if not sujeito:
        raise ValueError("item '%s' sem 'sujeito' nem 'prompt'" % item.get("arquivo"))
    tpl = PROMPT_HERO if item.get("tipo") == "hero" else PROMPT_FUNDO
    return tpl.format(sujeito=sujeito, primaria=perfil["cores"]["primaria"], metal="metallic gold")


def generate(prompt: str, size: str) -> bytes:
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("Defina OPENAI_API_KEY para usar a API do GPT.")
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    body = {
        "model": os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-1"),
        "prompt": prompt,
        "size": size,
        "quality": os.environ.get("OPENAI_IMAGE_QUALITY", "medium"),
        "n": 1,
    }
    req = urllib.request.Request(
        base + "/images/generations", data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        try:
            detail = json.loads(detail)["error"]["message"]
        except (ValueError, KeyError, TypeError):
            detail = detail[:300]
        raise RuntimeError("API recusou (%d): %s" % (e.code, detail)) from None
    except urllib.error.URLError as e:
        raise RuntimeError("Sem conexão com a API: %s" % e.reason) from None
    item = (data.get("data") or [{}])[0]
    if item.get("b64_json"):
        return base64.b64decode(item["b64_json"])
    if item.get("url"):
        with urllib.request.urlopen(item["url"], timeout=120) as resp:
            return resp.read()
    raise RuntimeError("A API respondeu sem imagem.")


def main() -> int:
    ap = argparse.ArgumentParser(description="Gera fundos e imagem do slide 1 pela API do GPT")
    ap.add_argument("plano", type=Path, help="imagens.json")
    ap.add_argument("--perfil", help="id ou caminho do perfil (sobrepõe o do plano)")
    ap.add_argument("--dry-run", action="store_true", help="mostra os prompts sem chamar a API")
    ap.add_argument("--refazer", action="store_true", help="gera de novo os arquivos que já existem")
    args = ap.parse_args()

    if not args.plano.is_file():
        print("Plano não encontrado: %s" % args.plano)
        return 1
    try:
        plano = json.loads(args.plano.read_text(encoding="utf-8"))
        perfil, _ = brand.load_perfil(args.perfil or plano.get("perfil"))
    except (ValueError, FileNotFoundError) as e:
        print("ERRO: %s" % e)
        return 1
    itens = plano.get("imagens") or []
    if not itens:
        print("O plano não tem imagens.")
        return 1

    base = args.plano.resolve().parent
    feitos = falhas = 0
    for it in itens:
        tipo = it.get("tipo", "fundo")
        if tipo not in SIZES or not it.get("arquivo"):
            print("ERRO: item inválido (tipo fundo|hero e 'arquivo' são obrigatórios): %s" % it)
            falhas += 1
            continue
        dest = (base / it["arquivo"]).resolve()
        if base not in dest.parents:
            print("ERRO: '%s' sai da pasta do carrossel." % it["arquivo"])
            falhas += 1
            continue
        try:
            prompt = build_prompt(it, perfil)
        except ValueError as e:
            print("ERRO: %s" % e)
            falhas += 1
            continue
        if args.dry_run:
            print("[%s %s] %s\n  %s\n" % (tipo, SIZES[tipo], it["arquivo"], prompt))
            continue
        if dest.exists() and not args.refazer:
            print("já existe, pulando: %s" % it["arquivo"])
            continue
        try:
            raw = generate(prompt, SIZES[tipo])
        except RuntimeError as e:
            print("FALHA %s: %s" % (it["arquivo"], e))
            falhas += 1
            if "OPENAI_API_KEY" in str(e):
                return 1
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw)
        feitos += 1
        print("ok  %s  (%s, %d KB)" % (it["arquivo"], SIZES[tipo], len(raw) // 1024))

    if not args.dry_run:
        print("\n%d imagem(ns) gerada(s), %d falha(s)." % (feitos, falhas))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())

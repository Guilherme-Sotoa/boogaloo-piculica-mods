#!/usr/bin/env python3
"""Monta o manifest.json de uma edicao e (com --publicar) publica no GitHub.

Uso:
  python tools/publicar.py "C:\\Users\\sotoa\\Downloads\\Mods Boogaloo Piculica v1.2.1"
  python tools/publicar.py "<pasta>" --publicar

Sem --publicar so mostra o que faria (nada e gravado nem enviado).
So biblioteca padrao. Precisa de git e gh (GitHub CLI) logado para --publicar.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = "Guilherme-Sotoa/boogaloo-piculica-mods"
RAIZ = Path(__file__).resolve().parent.parent
MANIFESTO = RAIZ / "manifest.json"
DEV = Path(r"C:\Users\sotoa\Downloads\Mods Boogaloo Dev")
PATCHNOTES_LANG = DEV / "ajustes/src/main/resources/assets/ajustes/lang/pt_br.json"
PATCHNOTES_INDICE = DEV / "ajustes/src/main/resources/data/ajustes/patchnotes.json"

# Os nossos mods: (nome para mostrar, prefixo do jar)
NOSSOS = [
    ("Plantio", "plantio-"),
    ("Estacoes", "estacoes-"),
    ("Nutricao", "nutricao-"),
    ("Ajustes", "ajustes-"),
]

# Mods de terceiros que entram no manifesto (editavel). Cada um:
# {"nome": ..., "arquivo": ..., "prefixo": ..., "url": ..., "sha256": ...}
# Os que ja estao no manifest.json continuam sem precisar repetir aqui.
TERCEIROS = [
    # Os 7 mods da instancia das racas que nao vem no pack 1.3.2 (escolha do Guilherme, 10/12/2026).
    # URL do Modrinth onde existe; senao, o CDN do CurseForge. sha256 conferido no download em 10/12/2026.
    {"nome": "NeoOrigins", "arquivo": "neoorigins-2.2.45-1.21.1.jar", "prefixo": "neoorigins-",
     "url": "https://cdn.modrinth.com/data/RUtQ9kfe/versions/Nay3yhHZ/neoorigins-2.2.45%2B1.21.1.jar",
     "sha256": "0b18d78d664cf5863b199a617af2a1afa6383a451df2194320c69bf390b0ba61"},
    {"nome": "Origins: Backgrounds", "arquivo": "Origins-Backgrounds-1.21.1-NeoOrigins-1.0.4.jar", "prefixo": "Origins-Backgrounds-",
     "url": "https://edge.forgecdn.net/files/9855/380/Origins-Backgrounds-1.21.1-NeoOrigins-1.0.4.jar",
     "sha256": "0acf2290ba08a04f5a50764f6ef40c364fec69e4168e3cca3390f44819d20bec"},
    {"nome": "Origins: More Backgrounds", "arquivo": "Origins-More-Backgrounds-1.21.1-NeoOrigins-1.0.4.jar", "prefixo": "Origins-More-Backgrounds-",
     "url": "https://edge.forgecdn.net/files/8875/590/Origins-More-Backgrounds-1.21.1-NeoOrigins-1.0.4.jar",
     "sha256": "0d21c5481bd3eed14b1c3db0c1533b807533b1552c6776e79c5e7a8151887012"},
    {"nome": "Origins: Classes Extended", "arquivo": "Origins-Classes-Ex-1.21.1-NeoOrigins-1.0.1.jar", "prefixo": "Origins-Classes-Ex-",
     "url": "https://edge.forgecdn.net/files/8393/343/Origins-Classes-Ex-1.21.1-NeoOrigins-1.0.1.jar",
     "sha256": "88dd5aa802c9e8fadb90c44e47555e0e245c1a611233ee5f77eddaf42054a024"},
    {"nome": "Origins Classes+", "arquivo": "origins_classes_plus_for_neoorigins-0.0.2-1.21.1.jar", "prefixo": "origins_classes_plus_for_neoorigins-",
     "url": "https://edge.forgecdn.net/files/10015/441/origins_classes_plus_for_neoorigins-0.0.2-1.21.1.jar",
     "sha256": "9b5cb28f2f9cb31d0c7721ffade076c7849761722a41f906ec2525828b17e02e"},
    {"nome": "EMI Ores", "arquivo": "emi_ores-1.3+1.21.1+neoforge.jar", "prefixo": "emi_ores-",
     "url": "https://cdn.modrinth.com/data/sG4TqDb8/versions/V2MXZKsX/emi_ores-1.3%2B1.21.1%2Bneoforge.jar",
     "sha256": "079e92666e61d0c15671f73f89191d6e5b71f4b70c6abbf97be273bd76a1ce52"},
    {"nome": "Nature's Compass", "arquivo": "NaturesCompass-1.21.1-3.4.0-neoforge.jar", "prefixo": "NaturesCompass-",
     "url": "https://cdn.modrinth.com/data/fPetb5Kh/versions/nFniEtJV/NaturesCompass-1.21.1-3.4.0-neoforge.jar",
     "sha256": "0e249ac11b2f916c5570d9679e188da652fa5664ba9cdb7be5dc9ff69497539c"},
    # Pedido do Guilherme (11/12/2026): Farmer's Delight na instancia das racas (so ele, sem os addons).
    # Mesmo jar do Boogaloo Piculica; o Modrinth achou pelo sha1, entao e o mesmo arquivo.
    {"nome": "Farmer's Delight", "arquivo": "FarmersDelight-1.21.1-1.3.4.jar", "prefixo": "FarmersDelight-",
     "url": "https://cdn.modrinth.com/data/R2OftAxM/versions/XTVZDOol/FarmersDelight-1.21.1-1.3.4.jar",
     "sha256": "139ad7696462c89c03eea463f805abffa552526c5dadaadae221dd9624cb197c"},
    # Pedido do Guilherme (11/12/2026): AE2 e Powah no lugar do Refined Storage (o RS fica, escondido pelo
    # Ajustes, porque o Boogaloo Core exige ele). GuideMe e o livro-guia que o AE2 e o Powah exigem.
    # Mesmos jars do FTB StoneBlock 4; o Modrinth achou pelo sha1, entao sao os mesmos arquivos.
    {"nome": "Applied Energistics 2", "arquivo": "appliedenergistics2-19.2.20.jar", "prefixo": "appliedenergistics2-",
     "url": "https://cdn.modrinth.com/data/XxWD5pD3/versions/7Ac6mXbf/appliedenergistics2-19.2.20.jar",
     "sha256": "219cbf2b3e677567d843ddeea568eda75db35dea545b04b7b904c8587c264077"},
    {"nome": "GuideMe", "arquivo": "guideme-21.1.22.jar", "prefixo": "guideme-",
     "url": "https://cdn.modrinth.com/data/Ck4E7v7R/versions/QeYKsstN/guideme-21.1.22.jar",
     "sha256": "108337ff98c706b18ed2fbec077b3337ba72c08f8b46a273534886280e89ef0d"},
    {"nome": "Powah", "arquivo": "Powah-6.2.10.jar", "prefixo": "Powah-",
     "url": "https://cdn.modrinth.com/data/KZO4S4DO/versions/1prWLuga/Powah-6.2.10.jar",
     "sha256": "0e604a7356111c1dd44a00ea42fc1aa960d9faeb978261349df1138fcee4d0b4"},
    # Pedido do Guilherme (11/12/2026): Sophisticated Backpacks no lugar da Traveler's Backpack (o Ajustes faz
    # os nomes da Traveler's nos dados do pack apontarem para ela). Do Modrinth, sha512 conferido no download.
    {"nome": "Sophisticated Core", "arquivo": "sophisticatedcore-1.21.1-1.5.49.2524.jar", "prefixo": "sophisticatedcore-",
     "url": "https://cdn.modrinth.com/data/nmoqTijg/versions/SK3rLYCp/sophisticatedcore-1.21.1-1.5.49.2524.jar",
     "sha256": "cdaa3d6e62ed490c3ae8ec517cb4f1cd194d2d5b2bdb0e1cfc9c7ae69a027688"},
    {"nome": "Sophisticated Backpacks", "arquivo": "sophisticatedbackpacks-1.21.1-3.26.27.2292.jar", "prefixo": "sophisticatedbackpacks-",
     "url": "https://cdn.modrinth.com/data/TyCTlI4b/versions/vhkbiwCN/sophisticatedbackpacks-1.21.1-3.26.27.2292.jar",
     "sha256": "3d5d0bc3912b3a340431fbee6540152a73f78d17c5e32b3f2e717e3a0d743988"},
]

# Prefixos que os amigos devem tirar (ficam .jar.antigo). Editavel.
REMOVER = [
    # Pedido do Guilherme (11/12/2026): Butcher's Delight Foods sai do pack (entrou na 1.2.9).
    "butchersdelightfoods-",
    # Pedido do Guilherme (11/12/2026): Traveler's Backpack sai; entra a Sophisticated Backpacks.
    "travelersbackpack-",
]

# Mudancas de config que o atualizador faz na instancia (tira itens de uma lista do .toml).
# Ficam no manifesto entre edicoes: o atualizador refaz a conferencia toda vez e nao mexe se ja estiver feito.
CONFIGS = [
    # Pedido do Guilherme (11/12/2026): o traco Hostil do Morph deixa de depender da conquista
    # antarchy:down_with_the_queen. Vale a config de quem hospeda o mundo.
    {"nome": "Morph: traco Hostil liberado", "arquivo": "config/morph.toml", "chave": "traitUnlockAdvancements",
     "tirar": ["traitHostile="],
     "mensagem": "Transformado em monstro, os monstros te ignoram sem precisar da conquista (acertar um monstro tira isso por 10 s)."},
    # Pedido do Guilherme (11/12/2026): tirar os chapeus dos bichos (mod Hats). Vale a config de quem hospeda.
    {"nome": "Hats: bichos sem chapeu", "arquivo": "config/hats-common.toml", "chave": "mobHatSpawnChance",
     "definir": "0.0",
     "mensagem": "Bichos novos nascem sem chapeu (os que ja tem continuam com o dele)."},
]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def edicao_da_pasta(pasta: Path) -> str:
    m = re.search(r"v(\d+\.\d+\.\d+)\s*$", pasta.name)
    if not m:
        sys.exit(f"Nao achei a edicao no nome da pasta: {pasta.name} (esperado '... vX.Y.Z')")
    return m.group(1)


def novidades(edicao: str):
    """Linhas em portugues da edicao, lidas do lang do Ajustes."""
    if not PATCHNOTES_LANG.exists():
        return [], f"aviso: nao achei {PATCHNOTES_LANG}"
    lang = json.loads(PATCHNOTES_LANG.read_text(encoding="utf-8"))
    pref = f"ajustes.patch.{edicao}."
    chaves = sorted((k for k in lang if k.startswith(pref) and k[len(pref):].isdigit()),
                    key=lambda k: int(k[len(pref):]))
    linhas = [lang[k] for k in chaves]
    aviso = None
    if PATCHNOTES_INDICE.exists():
        indice = json.loads(PATCHNOTES_INDICE.read_text(encoding="utf-8"))
        e = next((x for x in indice if x.get("edicao") == edicao), None)
        if e is None:
            aviso = f"aviso: a edicao {edicao} nao esta em patchnotes.json"
        elif e.get("linhas") != len(linhas):
            aviso = f"aviso: patchnotes.json diz {e.get('linhas')} linhas, achei {len(linhas)}"
    if not linhas:
        aviso = f"aviso: nenhuma novidade encontrada para a edicao {edicao}"
    return linhas, aviso


def rodar(cmd, **kw):
    print("  $ " + " ".join(str(c) for c in cmd))
    return subprocess.run(cmd, check=True, cwd=RAIZ, **kw)


def saida(cmd):
    return subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True)


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta", help="pasta de jars, ex.: 'Mods Boogaloo Piculica v1.2.1'")
    ap.add_argument("--publicar", action="store_true", help="cria a Release e envia o manifesto (sem isso, so mostra)")
    ap.add_argument("--so-manifesto", action="store_true", help="grava o manifest.json local e nao publica nada")
    a = ap.parse_args()

    pasta = Path(a.pasta)
    if not pasta.is_dir():
        sys.exit(f"Pasta nao existe: {pasta}")
    edicao = edicao_da_pasta(pasta)
    tag = f"v{edicao}"

    # jars nossos
    mods, jars = [], []
    for nome, pref in NOSSOS:
        achados = [p for p in pasta.glob("*.jar")
                   if p.name.lower().startswith(pref) and re.match(r"\d", p.name[len(pref):])]
        if len(achados) != 1:
            sys.exit(f"Esperava 1 jar '{pref}*' em {pasta}, achei {len(achados)}")
        jar = achados[0]
        jars.append(jar)
        mods.append({
            "nome": nome,
            "arquivo": jar.name,
            "prefixo": pref,
            "url": f"https://github.com/{REPO}/releases/download/{tag}/{jar.name}",
            "sha256": sha256(jar),
        })

    # terceiros: os que ja estavam no manifesto + a lista TERCEIROS (a lista vence por prefixo)
    nossos_pref = {p for _, p in NOSSOS}
    terceiros = {}
    if MANIFESTO.exists():
        antigo = json.loads(MANIFESTO.read_text(encoding="utf-8"))
        for m in antigo.get("mods", []):
            if m["prefixo"] not in nossos_pref and m["prefixo"] not in REMOVER:   # o que sai nao volta do manifesto antigo
                terceiros[m["prefixo"]] = m
    for m in TERCEIROS:
        terceiros[m["prefixo"]] = m
    mods.extend(terceiros.values())

    linhas, aviso = novidades(edicao)
    data = __import__("datetime").date.today().isoformat()
    manifesto = {"edicao": edicao, "data": data, "novidades": linhas, "mods": mods, "remover": REMOVER,
                 "configs": CONFIGS}
    texto = json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n"

    print(f"Edicao {edicao} ({tag}), pasta: {pasta}")
    for m in mods:
        print(f"  - {m['nome']:10} {m['arquivo']:32} {m['sha256'][:12]}...")
    if aviso:
        print(aviso)
    print(f"Novidades ({len(linhas)}):")
    for l in linhas:
        print("  * " + l)

    if a.so_manifesto and not a.publicar:
        MANIFESTO.write_text(texto, encoding="utf-8")
        print(f"\nGravei {MANIFESTO} (nada foi enviado).")
        return

    if not a.publicar:
        print("\n[modo seguro] Nada foi gravado nem enviado. Para publicar: acrescente --publicar")
        print("Faria: (1) conferir repositorio limpo, (2) gravar manifest.json,")
        print(f"       (3) gh release create {tag} <4 jars> --title 'Edicao {edicao}' --notes <novidades>,")
        print(f"       (4) git add manifest.json + commit + push")
        return

    # --- publicar ---
    if saida(["git", "rev-parse", "--is-inside-work-tree"]).returncode != 0:
        sys.exit("Esta pasta nao e um repositorio git. Rode 'git init' e conecte ao GitHub primeiro.")
    sujo = saida(["git", "status", "--porcelain"]).stdout.strip()
    if sujo:
        sys.exit("O repositorio tem mudancas nao salvas. Faca commit ou descarte antes:\n" + sujo)
    if saida(["git", "rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip() != "main":
        sys.exit("Va para a branch main antes de publicar.")
    if saida(["gh", "release", "view", tag, "--repo", REPO]).returncode == 0:
        sys.exit(f"A Release {tag} ja existe no GitHub. Use outra edicao (ou apague a Release).")

    notas = "\n".join("- " + l for l in linhas) or f"Edicao {edicao}"
    # a Release primeiro: so depois o manifesto aponta para ela
    # o Atualizar.bat vai junto: o link "releases/latest/download/Atualizar.bat" do README baixa direto
    rodar(["gh", "release", "create", tag, *[str(j) for j in jars], str(RAIZ / "Atualizar.bat"),
           "--repo", REPO, "--title", f"Edicao {edicao}", "--notes", notas])
    MANIFESTO.write_text(texto, encoding="utf-8")
    rodar(["git", "add", "manifest.json"])
    # a primeira edicao ja sobe com o repositorio: sem mudanca, nao ha o que salvar
    if saida(["git", "diff", "--cached", "--quiet"]).returncode != 0:
        rodar(["git", "commit", "-m", f"Edicao {edicao}"])
        rodar(["git", "push", "origin", "main"])
    print(f"\nPublicado. Os amigos ja podem rodar o Atualizar.bat (edicao {edicao}).")


if __name__ == "__main__":
    main()

# Mods do Boogaloo Piculica

Atualizador para os amigos: baixa e instala os mods novos do Guilherme (Plantio, Estações, Nutrição e Ajustes) na sua instalação do Integrated Boogaloo, sem você ficar copiando arquivo à mão.

## Como usar

1. Baixe o [`Atualizar.bat`](https://github.com/Guilherme-Sotoa/boogaloo-piculica-mods/releases/latest/download/Atualizar.bat) e guarde onde quiser. Só precisa baixar uma vez: ele sempre busca o atualizador mais novo.
2. **Feche o Minecraft.**
3. Dê dois cliques no `Atualizar.bat`.
4. Espere terminar e leia o resumo. Se aparecer "Tudo certo!", é só abrir o jogo.

Da próxima edição, repita só o passo 2 e o 3.

## O que ele faz

- Acha sozinho a sua instalação do Boogaloo no CurseForge (se tiver mais de uma, pergunta qual; se não achar, pede a pasta).
- Baixa a lista de mods da edição mais nova e confere cada arquivo antes de instalar.
- O que já está em dia, ele pula.
- **Não apaga nada.** Os mods antigos viram `.jar.antigo` na mesma pasta (o jogo ignora esses arquivos). Se algo der errado, é só tirar o `.antigo` do nome.
- Acerta algumas configs do pack quando o Guilherme muda uma regra (hoje: o traço Hostil do Morph não precisa mais de conquista). Antes de mexer, guarda o arquivo original como `.antigo` ao lado.
- Mostra as novidades da edição no fim.

## Se der erro

- **"O Minecraft está aberto"**: feche o jogo e tente de novo.
- **O Windows avisou "O Windows protegeu o computador" (SmartScreen)**: clique em **Mais informações** e depois em **Executar assim mesmo**. O arquivo é só um texto que roda o `atualizar.ps1` deste repositório; dá para abrir os dois no Bloco de Notas e conferir.
- **"Não consegui ler a lista de mods"**: veja a internet e tente de novo.
- **Algum mod com erro**: o resto continua instalado normalmente. Rode de novo; se repetir, mande o texto da janela para o Guilherme.

---

## Para o Guilherme

Para publicar uma edição nova (depois de montar a pasta `Mods Boogaloo Piculica vX.Y.Z` com os jars):

```
python tools/publicar.py "C:\Users\sotoa\Downloads\Mods Boogaloo Piculica vX.Y.Z"             # só mostra o que faria
python tools/publicar.py "C:\Users\sotoa\Downloads\Mods Boogaloo Piculica vX.Y.Z" --publicar  # publica
```

- A edição vem do nome da pasta. O script calcula o sha256 dos 4 jars nossos, lê as novidades em português do `pt_br.json` do Ajustes (`ajustes.patch.<edição>.N`), cria a Release `v<edição>` com os jars e o `Atualizar.bat` (`gh release create`) e só depois sobe o `manifest.json` (commit + push na `main`).
- Precisa do repositório limpo, na branch `main`, e do `gh` logado. Release repetida é recusada.
- `--so-manifesto` só grava o `manifest.json` local, sem enviar nada.
- Mods de terceiros (CurseForge/Modrinth) ficam no `manifest.json` com a URL do CDN e o sha256; o script mantém os que já estão lá. Para incluir um novo, acrescente em `TERCEIROS` no `tools/publicar.py`.
- Para fazer os amigos tirarem um mod, ponha o prefixo em `REMOVER` (ex.: `"croptopia-"`); ele vira `.jar.antigo` lá.
- Para mudar uma config dos amigos, acrescente em `CONFIGS` no `tools/publicar.py` (arquivo relativo à instância, a chave de uma lista do `.toml` e os prefixos dos itens a tirar). Para valer já, sem edição nova, ponha a mesma entrada em `configs` do `manifest.json` e faça push: o atualizador refaz a conferência a cada rodada e pula o que já está feito. Vale a config de quem hospeda o mundo.
- O `atualizar.ps1` precisa continuar salvo em UTF-8 **com BOM** (por causa dos acentos no PowerShell 5.1).
- Teste local sem rede: `.\atualizar.ps1 -Instancia "<pasta>" -Manifesto "<manifest.json local>"` (as URLs do manifesto podem ser `file:///...`).

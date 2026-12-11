# Atualizador dos mods do Boogaloo Piculica
# PowerShell 5.1, sem modulos extras. Nunca apaga jar: o que sai vira ".jar.antigo".
param(
    [string]$Instancia = '',
    [string]$Manifesto = 'https://raw.githubusercontent.com/Guilherme-Sotoa/boogaloo-piculica-mods/main/manifest.json',
    [switch]$SimularJogoAberto   # so para teste: finge que o Minecraft esta aberto
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch {}

function Titulo($t)  { Write-Host ''; Write-Host $t -ForegroundColor Cyan }
function Ok($t)      { Write-Host ('  [ok] ' + $t) -ForegroundColor Green }
function Aviso($t)   { Write-Host ('  [!]  ' + $t) -ForegroundColor Yellow }
function Erro($t)    { Write-Host ('  [X]  ' + $t) -ForegroundColor Red }

# Baixa (http/https), copia (file:/// ou caminho local) para o destino.
function Baixar($origem, $destino) {
    if ($origem -match '^file:///') {
        Copy-Item -LiteralPath ([Uri]$origem).LocalPath -Destination $destino -Force
    } elseif ($origem -match '^https?://') {
        Invoke-WebRequest -UseBasicParsing -Uri $origem -OutFile $destino -UserAgent 'BoogalooAtualizador/1.0'
    } else {
        Copy-Item -LiteralPath $origem -Destination $destino -Force
    }
}

# Renomeia para .jar.antigo (numera se ja existir um igual). Nunca apaga.
function Aposentar($caminho) {
    $alvo = $caminho + '.antigo'
    $n = 2
    while (Test-Path -LiteralPath $alvo) { $alvo = $caminho + '.antigo' + $n; $n++ }
    Rename-Item -LiteralPath $caminho -NewName (Split-Path $alvo -Leaf)
    return (Split-Path $alvo -Leaf)
}

# Jars da pasta mods que pertencem a um mod pelo prefixo ("plantio-" casa "plantio-1.0.0.jar",
# mas NAO "plantio-extra-2.0.jar": depois do prefixo tem que vir um numero).
function JarsDoMod($pasta, $prefixo, $exigirNumero) {
    $achados = @()
    foreach ($f in (Get-ChildItem -LiteralPath $pasta -Filter '*.jar' -File)) {
        if ($f.Name.StartsWith($prefixo, [StringComparison]::OrdinalIgnoreCase)) {
            $resto = $f.Name.Substring($prefixo.Length)
            if ((-not $exigirNumero) -or ($resto -match '^[0-9]')) { $achados += $f }
        }
    }
    return $achados
}

# Tira itens de uma lista de um arquivo .toml de config (ex.: traitUnlockAdvancements = ["a=b", "c=d"]).
# So mexe na linha da chave; guarda o original como "<arquivo>.antigo" antes de gravar.
# Devolve: 'ausente' (arquivo nao existe), 'sem-chave', 'em-dia' ou a lista dos itens tirados.
function TirarDaLista($arquivo, $chave, $prefixos) {
    if (-not (Test-Path -LiteralPath $arquivo)) { return 'ausente' }
    $utf8 = New-Object Text.UTF8Encoding $false
    $texto = [IO.File]::ReadAllText($arquivo, $utf8)
    $padrao = '(?m)^([ \t]*' + [Regex]::Escape($chave) + '[ \t]*=[ \t]*\[)([^\]\r\n]*)(\])'
    $m = [Regex]::Match($texto, $padrao)
    if (-not $m.Success) { return 'sem-chave' }
    $itens = @([Regex]::Matches($m.Groups[2].Value, '"((?:[^"\\]|\\.)*)"') | ForEach-Object { $_.Groups[1].Value })
    $fica = @(); $tirados = @()
    foreach ($i in $itens) {
        $sai = $false
        foreach ($p in $prefixos) { if ($i.StartsWith($p, [StringComparison]::OrdinalIgnoreCase)) { $sai = $true } }
        if ($sai) { $tirados += $i } else { $fica += $i }
    }
    if ($tirados.Count -eq 0) { return 'em-dia' }
    $lista = ($fica | ForEach-Object { '"' + $_ + '"' }) -join ', '
    $novo = $texto.Substring(0, $m.Index) + $m.Groups[1].Value + $lista + $m.Groups[3].Value + $texto.Substring($m.Index + $m.Length)
    $copia = $arquivo + '.antigo'
    $n = 2
    while (Test-Path -LiteralPath $copia) { $copia = $arquivo + '.antigo' + $n; $n++ }
    Copy-Item -LiteralPath $arquivo -Destination $copia
    [IO.File]::WriteAllText($arquivo, $novo, $utf8)
    return ,$tirados
}

# Troca o valor de uma chave simples de um .toml de config (ex.: mobHatSpawnChance = 0.6 -> 0.0).
# So mexe na primeira linha "chave = valor"; guarda o original como "<arquivo>.antigo" antes de gravar.
# Devolve: 'ausente', 'sem-chave', 'em-dia' ou o valor antigo.
function DefinirValor($arquivo, $chave, $valor) {
    if (-not (Test-Path -LiteralPath $arquivo)) { return 'ausente' }
    $utf8 = New-Object Text.UTF8Encoding $false
    $texto = [IO.File]::ReadAllText($arquivo, $utf8)
    $padrao = '(?m)^([ \t]*' + [Regex]::Escape($chave) + '[ \t]*=[ \t]*)([^\r\n#]*?)([ \t]*(#[^\r\n]*)?)(?=\r?$)'
    $m = [Regex]::Match($texto, $padrao)
    if (-not $m.Success) { return 'sem-chave' }
    $antes = $m.Groups[2].Value.Trim()
    if ($antes -eq $valor) { return 'em-dia' }
    $novo = $texto.Substring(0, $m.Groups[2].Index) + $valor + $texto.Substring($m.Groups[2].Index + $m.Groups[2].Length)
    $copia = $arquivo + '.antigo'
    $n = 2
    while (Test-Path -LiteralPath $copia) { $copia = $arquivo + '.antigo' + $n; $n++ }
    Copy-Item -LiteralPath $arquivo -Destination $copia
    [IO.File]::WriteAllText($arquivo, $novo, $utf8)
    return ('era ' + $antes)
}

Write-Host '=============================================' -ForegroundColor Cyan
Write-Host '  Atualizador dos mods do Boogaloo Piculica' -ForegroundColor Cyan
Write-Host '=============================================' -ForegroundColor Cyan

# 1. Jogo aberto?
if ($SimularJogoAberto -or (Get-Process -Name javaw -ErrorAction SilentlyContinue)) {
    Titulo 'O Minecraft esta aberto.'
    Erro 'Feche o jogo (e o launcher do CurseForge, se estiver rodando o jogo) e rode este arquivo de novo.'
    Erro 'Nada foi mexido.'
    exit 2
}

# 2. Instancia
$raizInstancias = Join-Path $env:USERPROFILE 'curseforge\minecraft\Instances'
if ($Instancia -eq '') {
    $cands = @()
    if (Test-Path -LiteralPath $raizInstancias) {
        $cands = @(Get-ChildItem -LiteralPath $raizInstancias -Directory |
            Where-Object { $_.Name -like '*Boogaloo*' -and (Test-Path -LiteralPath (Join-Path $_.FullName 'mods')) })
    }
    if ($cands.Count -eq 1) {
        $Instancia = $cands[0].FullName
    } elseif ($cands.Count -gt 1) {
        Titulo 'Achei mais de uma instalacao do Boogaloo. Qual voce quer atualizar?'
        for ($i = 0; $i -lt $cands.Count; $i++) { Write-Host ('  {0}) {1}' -f ($i + 1), $cands[$i].Name) }
        $r = Read-Host 'Digite o numero'
        $n = 0
        if (-not [int]::TryParse($r, [ref]$n) -or $n -lt 1 -or $n -gt $cands.Count) { Erro 'Numero invalido. Nada foi mexido.'; exit 1 }
        $Instancia = $cands[$n - 1].FullName
    } else {
        Titulo 'Nao achei o Boogaloo automaticamente.'
        Write-Host '  No CurseForge: clique com o botao direito no pack > Abrir pasta. Cole aqui o caminho dessa pasta.'
        $Instancia = (Read-Host 'Caminho da pasta').Trim('"').Trim()
    }
}
$Instancia = $Instancia.Trim('"')
if ((Split-Path $Instancia -Leaf) -ieq 'mods') { $pastaMods = $Instancia } else { $pastaMods = Join-Path $Instancia 'mods' }
if (-not (Test-Path -LiteralPath $pastaMods)) { Erro ('Nao existe a pasta mods em: ' + $Instancia); Erro 'Nada foi mexido.'; exit 1 }
Titulo 'Instalacao escolhida:'
Write-Host ('  ' + $pastaMods)

# 3. Manifesto
$tmp = Join-Path ([IO.Path]::GetTempPath()) ('boogaloo-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $tmp | Out-Null
try {
    $arqManifesto = Join-Path $tmp 'manifest.json'
    try {
        Baixar $Manifesto $arqManifesto
        $man = Get-Content -LiteralPath $arqManifesto -Raw -Encoding UTF8 | ConvertFrom-Json
    } catch {
        Erro 'Nao consegui ler a lista de mods (internet fora do ar?).'
        Erro $_.Exception.Message
        exit 1
    }

    $arqEdicao = Join-Path $pastaMods '.boogaloo-edicao.txt'
    $edicaoAntes = ''
    if (Test-Path -LiteralPath $arqEdicao) { $edicaoAntes = (Get-Content -LiteralPath $arqEdicao -Raw).Trim() }
    Titulo ('Edicao disponivel: ' + $man.edicao + ' (' + $man.data + ')')
    if ($edicaoAntes -ne '') { Write-Host ('  Edicao instalada agora: ' + $edicaoAntes) } else { Write-Host '  Edicao instalada agora: nenhuma registrada' }

    $atualizados = @(); $emDia = @(); $erros = @(); $removidos = @()

    # 4. Mods
    Titulo 'Conferindo os mods...'
    foreach ($m in $man.mods) {
        $nome = $m.nome
        try {
            $destino = Join-Path $pastaMods $m.arquivo
            $esperado = ([string]$m.sha256).ToLower()

            if (Test-Path -LiteralPath $destino) {
                $atual = (Get-FileHash -LiteralPath $destino -Algorithm SHA256).Hash.ToLower()
                if ($atual -eq $esperado) {
                    $outros = @(JarsDoMod $pastaMods $m.prefixo $true | Where-Object { $_.Name -ine $m.arquivo })
                    foreach ($o in $outros) { $novoNome = Aposentar $o.FullName; Aviso ($nome + ': versao antiga sobrando guardada como ' + $novoNome) }
                    Ok ($nome + ': ja em dia (' + $m.arquivo + ')')
                    $emDia += $nome
                    continue
                }
            }

            Write-Host ('  ... baixando ' + $nome + ' (' + $m.arquivo + ')')
            $baixado = Join-Path $tmp $m.arquivo
            Baixar $m.url $baixado
            $hash = (Get-FileHash -LiteralPath $baixado -Algorithm SHA256).Hash.ToLower()
            if ($hash -ne $esperado) {
                Erro ($nome + ': o arquivo baixado esta diferente do esperado. NAO instalei e nao mexi no que voce tinha.')
                $erros += $nome
                continue
            }

            # confere ok: aposenta as versoes antigas (e o mesmo nome com conteudo diferente) e poe a nova
            $velhos = @(JarsDoMod $pastaMods $m.prefixo $true)
            $guardados = @()
            try {
                foreach ($v in $velhos) { $guardados += ,@($v.FullName, (Aposentar $v.FullName)) }
                Move-Item -LiteralPath $baixado -Destination $destino -Force
            } catch {
                # desfaz: devolve o que foi renomeado
                foreach ($g in $guardados) {
                    $volta = $g[0] + '.antigo'
                    if (-not (Test-Path -LiteralPath $g[0])) { try { Rename-Item -LiteralPath (Join-Path (Split-Path $g[0]) $g[1]) -NewName (Split-Path $g[0] -Leaf) } catch {} }
                }
                throw
            }
            $ant = ($guardados | ForEach-Object { $_[1] }) -join ', '
            if ($ant -ne '') { Ok ($nome + ': atualizado para ' + $m.arquivo + ' (antigo guardado: ' + $ant + ')') }
            else { Ok ($nome + ': instalado ' + $m.arquivo) }
            $atualizados += $nome
        } catch {
            Erro ($nome + ': deu erro: ' + $_.Exception.Message)
            $erros += $nome
        }
    }

    # 5. Remover
    if ($man.remover) {
        foreach ($pref in $man.remover) {
            if ([string]::IsNullOrWhiteSpace($pref)) { continue }
            foreach ($f in (JarsDoMod $pastaMods $pref $false)) {
                try { $novoNome = Aposentar $f.FullName; Ok ('Retirado ' + $f.Name + ' (guardado como ' + $novoNome + ')'); $removidos += $f.Name }
                catch { Erro ('Nao consegui retirar ' + $f.Name + ': ' + $_.Exception.Message); $erros += $f.Name }
            }
        }
    }

    # 6. Configs (ex.: liberar um traco do Morph). Arquivo ausente nao e erro: o pack pode nao ter o mod.
    $ajustados = @()
    if ($man.configs) {
        Titulo 'Conferindo as configs...'
        $raizInst = Split-Path $pastaMods -Parent
        foreach ($c in $man.configs) {
            $nome = $c.nome
            try {
                if ($null -ne $c.definir) { $r = DefinirValor (Join-Path $raizInst $c.arquivo) $c.chave ([string]$c.definir) }
                else { $r = TirarDaLista (Join-Path $raizInst $c.arquivo) $c.chave @($c.tirar) }
                if ($r -is [string] -and $r -eq 'ausente') { Aviso ($nome + ': ' + $c.arquivo + ' nao existe nesta instalacao, nada a fazer') }
                elseif ($r -is [string] -and $r -eq 'sem-chave') { Aviso ($nome + ': nao achei ' + $c.chave + ' em ' + $c.arquivo + ', nada mexido') }
                elseif ($r -is [string] -and $r -eq 'em-dia') { Ok ($nome + ': ja em dia') }
                else {
                    if ($null -ne $c.definir) { Ok ($nome + ': feito (' + $c.chave + ' = ' + $c.definir + ', ' + $r + '; copia do original: ' + (Split-Path $c.arquivo -Leaf) + '.antigo)') }
                    else { Ok ($nome + ': feito (tirado ' + (@($r) -join ', ') + '; copia do original: ' + (Split-Path $c.arquivo -Leaf) + '.antigo)') }
                    if ($c.mensagem) { Write-Host ('       ' + $c.mensagem) }
                    $ajustados += $nome
                }
            } catch {
                Erro ($nome + ': deu erro: ' + $_.Exception.Message)
                $erros += $nome
            }
        }
    }

    # 7. Resumo
    Titulo 'Resumo'
    Write-Host ('  Atualizados: ' + $atualizados.Count + $(if ($atualizados.Count) { '  (' + ($atualizados -join ', ') + ')' } else { '' }))
    Write-Host ('  Ja em dia:   ' + $emDia.Count + $(if ($emDia.Count) { '  (' + ($emDia -join ', ') + ')' } else { '' }))
    if ($removidos.Count) { Write-Host ('  Retirados:   ' + $removidos.Count + '  (' + ($removidos -join ', ') + ')') }
    if ($ajustados.Count) { Write-Host ('  Configs:     ' + $ajustados.Count + '  (' + ($ajustados -join ', ') + ')') }
    if ($erros.Count) { Write-Host ('  COM ERRO:    ' + $erros.Count + '  (' + ($erros -join ', ') + ')') -ForegroundColor Red }

    if ($man.novidades) {
        Titulo ('Novidades da edicao ' + $man.edicao)
        foreach ($l in $man.novidades) { Write-Host ('  - ' + $l) }
    }

    if ($erros.Count -eq 0) {
        Set-Content -LiteralPath $arqEdicao -Value $man.edicao -Encoding ASCII
        Titulo 'Tudo certo! Pode abrir o jogo.'
        exit 0
    } else {
        Titulo 'Terminou com erros. A edicao NAO foi marcada como instalada.'
        Write-Host '  Rode de novo; se repetir, mande o texto desta janela para o Guilherme.'
        exit 3
    }
} finally {
    Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
}

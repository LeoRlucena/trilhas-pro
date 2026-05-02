# Python Converter - Normalizacao e Conversao de Audio/Video

Projeto em Python com interface grafica (Tkinter) para processar trilhas de video, aplicando:

- ajuste de tom por semitons (pitch)
- normalizacao de loudness com o filtro loudnorm
- exportacao em MP3 e/ou video com novo audio

## Estrutura

- `app_normalizador_mp3.py`: versao focada em gerar MP3 normalizado.
- `meu_app/app_trilhas.py`: versao com opcoes de saida (MP3, video ou ambos).

## Funcionalidades

- adicionar arquivos de video individualmente ou por pasta
- definir semitons por faixa selecionada ou para todas as faixas
- normalizar audio para alvo de loudness consistente
- exportar MP3 em 320 kbps
- exportar video com audio processado (na versao `app_trilhas.py`)
- acompanhar status por trilha e log em tempo real

## Formatos de entrada

Extensoes aceitas:

- `.mp4`
- `.mkv`
- `.mov`
- `.webm`
- `.avi`
- `.flv`

## Requisitos

- Python 3.10+
- FFmpeg instalado

## Instalacao do FFmpeg no Windows

Voce pode instalar de 3 formas. Escolha uma:

### Opcao 1: winget (recomendado)

```powershell
winget install Gyan.FFmpeg
```

### Opcao 2: Chocolatey

```powershell
choco install ffmpeg -y
```

### Opcao 3: manual

1. Baixe um build completo do FFmpeg (full build).
2. Extraia para uma pasta, por exemplo: `C:\ffmpeg`.
3. Adicione `C:\ffmpeg\bin` no PATH do Windows.
4. Feche e abra o PowerShell novamente.

### Verificando instalacao

```powershell
ffmpeg -version
ffmpeg -filters | Select-String rubberband
```

Se o segundo comando nao retornar nada, seu FFmpeg nao tem suporte ao filtro `rubberband`.
Nesse caso, use semitons `0` ou instale uma versao full com esse filtro.

### Importante sobre mudanca de tom

Para usar semitons diferentes de `0`, o FFmpeg precisa ter suporte ao filtro `rubberband`.

Sem isso:

- ainda e possivel processar com semitons `0`
- nao sera possivel mudar o tom mantendo a velocidade

## Como executar

Na raiz do projeto:

```powershell
python app_normalizador_mp3.py
```

Ou, para a versao mais completa:

```powershell
python meu_app/app_trilhas.py
```

## Fluxo de uso

1. Adicione arquivos ou uma pasta com videos.
2. Ajuste os semitons (individual ou em lote).
3. Escolha a pasta de saida.
4. No app de trilhas, selecione o modo de exportacao.
5. Inicie o processamento e acompanhe o log.

## Saida gerada

Os arquivos sao gravados por padrao em uma pasta `output` (ou na pasta escolhida na interface), com nomes no formato:

- MP3: `nome_arquivo_{semitons}_normalizado.mp3`
- Video: `nome_arquivo_{semitons}_video_normalizado.mp4`

## Publicando no GitHub

Se ainda nao publicou, na pasta do projeto rode:

```powershell
git add .
git commit -m "Primeiro commit"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/SEU_REPO.git
git push -u origin main
```

## Licenca

Defina a licenca que preferir (por exemplo, MIT) antes de distribuir o projeto publicamente.

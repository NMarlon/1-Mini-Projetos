# 15 — Auditoria de envio aos alunos (26/11/2026)

Medição feita pelo GESTOR antes de liberar o app para os alunos do Pathway.
Regra: relatório de execução é hipótese; aqui vale o comando e a saída.

Máquina de teste: Windows 11, 12 threads; pacotes extraídos em
`%LOCALAPPDATA%\hermes\profiles\pdf-tts\cache\scratch\iso\Pathway PDF TTS`
(principal) e `...\scratch\aluno-pyinstaller\Pathway PDF TTS (PyInstaller)`.

## 1. O que foi medido

| Item | Resultado | Como |
|---|---|---|
| Abre o pacote principal? | Sim. `/api/health` 200 em **31 s** (partida fria, env limpo); segunda abertura usa a instância existente em **2 s** | `Start-Process` + `curl /api/health` |
| Abre o pacote PyInstaller? | Sim, `/api/health` 200 em **31 s** | idem |
| Pede algo que o aluno não tem? | Não para abrir. **Internet é obrigatória** para sintetizar (Edge TTS). Sem internet: job falha em **111 s** com `RuntimeError: A síntese ou a montagem falhou; veja o log e use --resume.` | job `d47a50b3e16a` |
| Voz pt-BR do Windows? | Não é usada. O motor é Edge TTS (nuvem); não depende de voz SAPI instalada | grep no codice + teste offline |
| Conversão real (MKT 120, 113 págs) | Análise **11,4 s**, 1.499 chunks; job completo em **36 min 15 s** (23:19:40 → 23:55:55), áudio **3 h 41 min 30 s** | job `ce3eb42c2983`, `ffprobe` |
| Saída | **409 MB**, 31 arquivos, em `output\AUTO-MKT-120-18ad\` (dentro da pasta extraída): 8 capítulos × (mp3, m4b, srt) + `-completo.mp3` 106,3 MB + `-completo.m4b` 107,4 MB + capa + `coverage.json` + `README.md` | `ls`, `du`, `ffprobe` |
| Formato do áudio | MP3 64 kbps, mono, 24 kHz; M4B com **77 marcadores** de capítulo para 8 partes do livro | `ffprobe` |
| Legendas | 2.998 cues no total; S02 com 163 | `grep -c "-->"` |
| Cache por livro | **2,4 GB** (`work` 1,8 GB + `wav` 557 MB) e **nunca é apagado** | `du -sh` |
| Disco | Único aviso: upload recusado com < 200 MB livres (`api.py`, HTTP 507). Nada durante a geração; `doctor` checa 3 GB, mas só na CLI | leitura de `api.py`/`cli.py` |
| PDF escaneado | `/api/analyze` devolve avisos em pt-BR e a UI **desabilita** "Gerar áudios" (`app.js:170-176`, `text_pages=0`); chamando a API por fora, o job falha com `ValueError: Este PDF não tem camada de texto. A v1 não consegue narrar PDFs escaneados; use um PDF com texto ou aguarde o OCR.` | `/tests/escaneado-simulado.pdf`; código |
| Frescor do pacote | ZIPs de **19/11 12:11:34** e **12:12:38**; último commit em `src/` é `a0fccef` de 12:13:51, mas o conteúdo é **idêntico** ao HEAD (diff de `jobs.py`, `launcher.py`, `api.py`, `cli.py`, `app.js`, `index.html`) | `diff -q`, `git log` |
| Assinatura | Principal: **Valid**, `CN=Python Software Foundation`. PyInstaller: **NotSigned** | `Get-AuthenticodeSignature` |
| Testes | 60 passam (`pytest -q`, 60 pontos, exit 0) | `pytest` |
| Cancelar conversão | Não há botão nem endpoint; fechar a janela mata o job. Ao reabrir, `_mark_interrupted` marca "interrompido" e manda gerar de novo (reaproveita cache) | leitura de `jobs.py` + API |

## 2. Bugs abertos (medidos)

| ID | Sev. | Defeito | Reprodução | Evidência |
|---|---|---|---|---|
| B01 | Alta | Sem internet, o aluno espera **~2 min** e recebe erro técnico que não diz "sem internet" | desligar rede, gerar job | `RuntimeError: A síntese ou a montagem falhou; veja o log e use --resume.` (job `d47a50b3e16a`) |
| B02 | Alta | Progresso congela em **"montando 5/9"** durante toda a montagem | gerar livro grande e olhar a tela | preso de 23:37 a 23:55 (18 min); causa: `jobs.py` só atualiza quando `current % 5 == 0` |
| B03 | Alta | **2,4 GB de cache** por livro, sem aviso, sem limpeza; pico ~2,8 GB com a saída | converter um livro e ver a pasta | `du`: cache 2,4 GB + output 409 MB; nenhum `rmtree`/botão de limpeza no código |
| B04 | Média | Abertura de **31 s sem nenhuma janela/feedback** | duplo clique no .exe | cronômetro até `/api/health`; E048 |
| B05 | Média | Uma montagem de livro grande morreu sem traceback (`crash.log` vazio) | — (não reproduzido) | E053; a mesma conversão completou depois em 36 min |
| B06 | Baixa | Erro manda "veja o log", mas `logs/job-<id>.log` **não existe** | forçar erro e procurar o arquivo | `ls logs/job-ce3eb42c2983.log` → ausente |
| B07 | Baixa | Se a máquina tem `PYTHONPATH` (comum com Anaconda), o app não abre: `ImportError` de `pydantic_core` | `set PYTHONPATH=...` e abrir | `launcher.log` + "Não foi possível iniciar a interface" |
| B08 | Cosmético | Só no caminho API: prefixo `ValueError:` e "aguarde o OCR" (feature inexistente). Na UI o botão **Gerar** é desabilitado | chamar `/api/jobs` direto | código + resposta da API |
| B09 | Cosmético | 1 fala em inglês do rodapé de licença é narrada | ouvir S01 | S01.srt cue 2: "link, but it is not searchable or listed elsewhere." |
| B10 | Cosmético | Páginas sem áudio (61, 75, 100) só aparecem no `coverage.json`, não na tela | gerar MKT 120 | `coverage.json` |
| B11 | Cosmético | Exercícios em inglês do próprio PDF são lidos com voz pt-BR | ouvir S07 | S07.srt: "Task: Complete the WhatsApp assignment..." |
| B12 | Baixa | PDF com senha: metade da mensagem em inglês ("File has not been decrypted") | analisar PDF protegido | E050 (medido na mesma rodada) |

## 3. Veredito

**Não enviar ainda.** O app funciona ponta a ponta (abre, converte 113 páginas,
gera MP3/M4B/SRT com capítulos), mas três defeitos vão gerar suporte em massa:
sem internet (B01), tela travada na montagem (B02) e disco (B03). Com 1 GB
livre — o número que circula — o aluno **falha no meio**: o pico medido é 2,8 GB.

Corrigidos B01–B03 e atualizado o tutorial (DOCS/13), dá para enviar com
ressalvas: internet obrigatória, 3 GB livres, esperar até ~40 s na abertura,
Smart App Control, não fechar durante a montagem.

## 4. Conserto proposto (aguardando autorização do Gerente)

1. **B01**: checar conectividade com o Edge TTS no início do job (ou traduzir
   falha de rede) e mostrar: "Sem internet. O app precisa de conexão para gerar
   as vozes. Verifique e tente de novo." Sem stack trace.
2. **B02**: atualizar o progresso a cada capítulo na montagem e sempre que a
   mensagem mudar (`current % 5` só na síntese); texto "montando capítulo X de 9".
3. **B03**: checar espaço **antes** de iniciar (livro ≈ nº de páginas × 25 MB,
   mínimo 3 GB), avisar em pt-BR e oferecer "limpar cache" ao final; apagar
   `cache/<key>/wav` depois da montagem.
4. **B04**: janela Tk "Abrindo o Pathway PDF TTS…" antes da varredura de portas.
5. **B06**: gravar `logs/job-<id>.log` ou remover a frase "veja o log".
6. **B07**: launcher limpar `PYTHONPATH`/`PYTHONHOME` do processo filho.
7. **B08/B12**: remover prefixo técnico e a menção a OCR/inglês nas mensagens
   da API (cosmético; a UI já bloqueia PDF sem texto).
8. **B09–B11**: backlog (qualidade de conteúdo).

## 5. Não testado

- SmartScreen/Smart App Control em máquina limpa (só a assinatura foi medida).
- Antivírus de terceiros bloqueando o `.exe` renomeado.
- Voz instalada: não removi vozes do Windows; a dependência de internet foi
  provada pelo teste offline e pelo código.
- Windows 10 e máquinas de 4 threads (tempo de montagem tende a subir).
- Fechar a janela no meio de um job e reabrir (comportamento lido no código,
  não executado).

## 6. Comandos registrados

```
Start-Process "<pkg>\Pathway PDF TTS.exe"; curl -m1 127.0.0.1:8765/api/health
curl -s -X POST -H "Content-Type: application/json" -d '{"upload_id":"..."}' 127.0.0.1:8911/api/jobs
curl -s 127.0.0.1:8911/api/jobs/ce3eb42c2983
ffprobe -show_entries format=duration,size -show_chapters ...-completo.m4b
du -sh output/AUTO-MKT-120-18ad cache/auto_18adcb265c
env -u PYTHONPATH .venv/Scripts/python.exe -m pytest -q
powershell Get-AuthenticodeSignature "<pkg>\Pathway PDF TTS.exe"
```

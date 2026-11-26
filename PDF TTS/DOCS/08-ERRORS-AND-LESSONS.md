# 08 — Erros e aprendizados

Registro vivo. Toda vez que algo der errado, anote aqui **o erro**, **a causa**,
**a solução** e **como evitar**. A próxima IA não deve cair nos mesmos buracos.

---

## E001 — `py --version` aponta para Python 3.15

**Erro:** `py --version` retornou 3.15.2, mas o projeto precisa de 3.11.
**Causa:** o launcher `py` escolhe a versão mais nova por padrão.
**Solução:** usar sempre `py -3.11 -m venv .venv` e ativar o `.venv`.
**Evitar:** `doctor` valida `sys.version_info` e avisa se não for 3.11.

---

## E002 — Console PowerShell quebra acentos (cp1252)

**Erro:** `UnicodeEncodeError: 'charmap' codec can't encode character`.
**Causa:** encoding padrão do console Windows.
**Solução:** definir `PYTHONUTF8=1` e `PYTHONIOENCODING=utf-8`; escrever arquivos
com `encoding="utf-8"`.
**Evitar:** scripts PowerShell e `doctor` configuram as variáveis.

---

## E003 — PDFs com ligaduras tipográficas

**Erro:** texto extraído contém `ﬁ`, `ﬂ`, `ﬀ`, `ﬃ`, `ﬄ`.
**Causa:** fontes do PDF usam ligaduras.
**Solução:** mapa de substituição em `clean.py`.
**Evitar:** teste `test_clean_ligatures` e assert de que nenhum bloco contém
U+FB00–U+FB06.

---

## E004 — Ícones em Private Use Area viram lixo

**Erro:** caracteres `\uf584`, `\uf6b0` etc. no texto.
**Causa:** ícones/checkboxes do layout do PDF.
**Solução:** remover faixas PUA; `\uf584` marca opções de quiz e pode virar
“Opção:”.
**Evitar:** assert de que nenhum bloco contém U+E000–U+F8FF.

---

## E005 — Falso positivo de “Semana N” no sumário

**Erro:** a página 12 do MKT lista “Semana 1…7” em fonte de corpo; uma detecção
ingênua criaria 7 aulas ali.
**Causa:** regex sem contexto de fonte/posição.
**Solução:** faixas de página explícitas em `projects.yaml` + exigir fonte de
título e posição no topo.
**Evitar:** teste de estrutura nas páginas 2–3 e 12 do MKT.

---

## E006 — Ordem de texto confusa em páginas com referências/opções

**Erro:** COM p. 21 mistura questão, referências, títulos de S01 e opções.
**Causa:** o PDF foi montado com múltiplos blocos/colunas.
**Solução:** classificar referências por fonte/tamanho e remover; manter as
questões; revisar `manuscript.md`.
**Evitar:** inspeção manual das páginas 19–23, 51–52, 82, 125–126, 158–159,
196–197.

---

## E007 — `edge-tts` cria arquivo vazio e sai com código 0

**Erro:** ao testar vozes inexistentes (`pt-BR-ElzaNeural` etc.), o CLI criou
arquivos de 0 bytes e o `ffprobe` falhou com “Invalid data found”.
**Causa:** o CLI não valida o áudio recebido.
**Solução:** usar a API Python, capturar `NoAudioReceived`, validar tamanho e
duração com `ffprobe`, marcar `invalid` e repetir.
**Evitar:** nunca confiar no exit code; sempre validar o artefato.

---

## E008 — `edge-tts` tem falhas intermitentes (WebSocket 1006)

**Erro:** `NoAudioReceived: No audio was received` em algumas requisições.
**Causa:** instabilidade do serviço não oficial.
**Solução:** retry com backoff, concorrência 1–4, cache por chunk.
**Evitar:** não rodar 20 requisições em paralelo; não perder progresso.

---

## E009 — ThalitaMultilingual é ~3x mais lenta

**Erro:** geração de 24 s de áudio levou 15,5 s (vs. 7,3 s da Francisca).
**Causa:** modelo multilíngue maior.
**Solução:** Francisca como padrão; Thalita só se o inglês do MKT incomodar.
**Evitar:** medir latência antes de escolher a voz para 11 h de áudio.

---

## E010 — Kokoro é fraco em pt-BR

**Erro:** as vozes pt-BR do Kokoro têm Elo 1.633 e nota ~5,6; o resultado soa
pior que o Edge.
**Causa:** pouco treino em português.
**Solução:** não usar Kokoro neste projeto; fallback local é Phonon/Pocket.
**Evitar:** não assumir que “modelo popular em inglês” é bom em pt-BR.

---

## E011 — PyMuPDF é AGPL

**Erro:** a opção mais fácil para layout (`fitz`) é AGPL.
**Causa:** licença do PyMuPDF.
**Solução:** usar `pdfplumber` (MIT) + `pypdfium2` para capa.
**Evitar:** verificar licença antes de adicionar dependência.

---

## E012 — PDFs e texto não podem ir para repo público

**Erro:** o repo `NMarlon/1-Mini-Projetos` é público; os PDFs são material
didático possivelmente protegido.
**Causa:** decisão de transparência do usuário + copyright.
**Solução:** `input/` e `content/` no `.gitignore`; commitar só código/docs/
manifests. O usuário escolheu essa opção explicitamente.
**Evitar:** nunca rodar `git add -f` nesses diretórios.

---

## E013 — `pypdf` não encontra outline/índice

**Erro:** `PdfReader.outline` retorna vazio nos dois PDFs.
**Causa:** PDFs montados por `pdf-merger-js`/`pdf-lib`, sem bookmarks.
**Solução:** estrutura detectada por conteúdo + faixas de página.
**Evitar:** não depender de outline.

---

## E014 — `ffmpeg` instalado em dois caminhos

**Erro:** `where.exe ffmpeg` retornou duas versões (9.0.1 e 9.0.2).
**Causa:** instalações antigas do winget.
**Solução:** usar o primeiro do PATH; `doctor` mostra a versão e o caminho.
**Evitar:** não fixar caminho absoluto sem fallback.

---

## E015 — Sem GPU NVIDIA

**Erro:** `nvidia-smi` não existe.
**Causa:** máquina com Intel UHD.
**Solução:** Edge TTS é nuvem; montagem é CPU. Modelos locais pesados ficam no
backlog.
**Evitar:** não planejar XTTS/F5/Orpheus local sem GPU.

---

## E016 — `uv` e `gh` não estão instalados

**Erro:** comandos `uv`/`gh` não encontrados.
**Causa:** ambiente limpo.
**Solução:** usar `pip`/`venv` e `git` puro. Não depender de `gh` para commits.
**Evitar:** scripts devem checar ferramentas opcionais.

---

## E017 — Áudio é grande demais para Git

**Erro:** ~1,2 GB de áudio + cache.
**Causa:** 11 h de fala em MP3/M4B.
**Solução:** `output/` e `cache/` no `.gitignore`; manifests versionados.
**Evitar:** nunca `git add output`.

---

## E018 — Nomes com espaços/acentos

**Erro:** caminhos como `PDF TTS`, `Livro texto COM 150-1.pdf`.
**Causa:** nomes originais.
**Solução:** `pathlib`, aspas nos comandos, slugs ASCII para saída.
**Evitar:** não renomear os PDFs sem atualizar `projects.yaml` e o SHA-256.

---

## E019 — PowerShell scanner rejeita heredoc complexo

**Erro:** `Portable shell scanner cannot analyze command: invalid-structure` ao
passar um script Python com `^`/`\b` em `python -c`.
**Causa:** o scanner do shell não lida bem com certos caracteres.
**Solução:** usar `python -c @"..."@` (here-string) ou criar um arquivo `.py`
temporário.
**Evitar:** para scripts longos, criar arquivo; não abusar de one-liners.

---

## E020 — `content/` é derivado e não versionado

**Erro:** ao clonar o repo em outra máquina, `content/` não existe.
**Causa:** decisão de copyright.
**Solução:** copiar os PDFs para `input/`, rodar `extract`/`segment`.
**Evitar:** documentar o checklist de clone novo em `05-OPERATIONS.md`.

---

## E021 — Caminho digitado errado criou pasta fora do repo

**Erro:** ao criar `cli.py`, o caminho foi digitado como
`C:\MarlonScripts\1-IMini-Projetos\...` (com “I” extra), criando uma pasta fora
do repositório.
**Causa:** erro de digitação em caminho absoluto.
**Solução:** a pasta foi removida e o arquivo foi criado no caminho correto.
**Evitar:** usar caminhos relativos dentro do projeto (`PDF TTS/...`) e conferir
`git status`/`Test-Path` após criar arquivos.

---

## E022 — `resegment` leu blocos já mutados

**Erro:** depois de transformar “Conclusão” em subseção, o `resegment` não a
reconhecia mais como seção, porque o `blocks.jsonl` já estava com `kind=heading`.
**Causa:** a segmentação mutava `block.kind` e gravava o bloco mutado.
**Solução:** adicionar `original_kind`/`original_level` ao `Block`; a segmentação
restaura a classificação original antes de reestruturar.
**Evitar:** nunca usar o campo mutável como fonte de verdade para reprocessar.
Mantenha o “cru” separado do “renderizado”.

---

## E023 — Falsos positivos de tabela em listas/quizzes

**Erro:** `page.find_tables()` detectou “tabelas” de 1 coluna nos quizzes,
listas de vocabulário e respostas.
**Causa:** o detector infere tabelas por alinhamento de texto.
**Solução:** aceitar apenas tabelas com ≥ 2 colunas **efetivas** (células
preenchidas) e ≥ 2 linhas. Tabelas reais (p52, p72, p86) têm 3–4 colunas.
**Evitar:** sempre inspecionar `table.extract()` antes de usar; ignorar tabelas
de 1 coluna.

---

## E024 — `small_print` dropava conteúdo com “Fonte:”

**Erro:** legendas como “Percepção é como... Fonte: Pexels.com” eram descartadas
inteiras.
**Causa:** a regra dropava qualquer texto pequeno que contivesse “Fonte:”.
**Solução:** dropar apenas linhas que **começam** com Fonte/Atributo/etc.;
quando o crédito está no fim, remover só o crédito (`strip_attribution`).
**Evitar:** separar “é crédito?” de “contém crédito?”.

---

## E025 — Modo de referência dropava instruções seguintes

**Erro:** em p169, o parágrafo “Compartilhe sua opinião...” foi classificado
como referência e removido; em outros casos, instruções após uma citação eram
descartadas.
**Causa:** score de referência alto por “Conferência Geral” + ano; modo de
referência agressivo.
**Solução:** parágrafos com ≥ 2 frases ou > 300 chars não são referência;
modo de referência só continua para fragmentos de citação (curtos, minúsculos,
publisher/periódico). Caso contrário, encerra o modo.
**Evitar:** testar páginas com citações no meio de exercícios (COM 169, 158).

---

## E026 — Deduplicação global de títulos juntou seções diferentes

**Erro:** “Introdução” da semana e “Introdução” de uma tarefa foram fundidas,
puxando o conteúdo da tarefa para a introdução.
**Causa:** deduplicação por título em toda a semana.
**Solução:** não deduplicar títulos globalmente; remover apenas seções vazias e
tratar “Introdução/Conclusão” dentro de tarefa/estudo de caso como subseção.
**Evitar:** títulos genéricos podem se repetir legitimamente; use contexto
(tipo da seção + página) em vez de texto puro.

---

## E027 — “COM” case-insensitive virava “com”

**Erro:** “Preencha ________ com cuidado” virou “Preencha lacuna C O M cuidado”.
**Causa:** a substituição de siglas usava `re.IGNORECASE`; `\bCOM\b` casou com
“com”.
**Solução:** `case_sensitive: true` nas siglas; o normalizador respeita o campo.
**Evitar:** qualquer sigla curta (COM, TI, IA, RH) deve ser case-sensitive.

---

## E028 — Notas de rodapé colavam no texto

**Erro:** “melhor.6” → “melhor. seis.”; “Tusler10” → “Tusler10”; “favor.11
Essas” → “favor.onze”.
**Causa:** números de nota no fim/início de frases e anexados a palavras.
**Solução:**
- remover `([.!?"”’])\s*\d{1,3}` quando seguido de espaço+maiúscula/fim;
- remover dígitos anexados a palavra minúscula antes de pontuação/espaço;
- separar letra+número (`Week4` → `Week 4`) **depois** das notas e antes dos
  números.
**Evitar:** testar páginas com notas de rodapé (COM 36, 47, 151, 196, 221).

---

## E029 — Fragmentos de frase viravam chunks isolados

**Erro:** chunks “Essa.”, “Peço que.”, “Uma pequena.”, “A fórmula é.”.
**Causa:** o PDF quebra a frase em blocos por layout; o chunker tratava cada
bloco como independente.
**Solução:** pós-processar a seção: fragmentos < 30 chars são fundidos com o
**próximo** chunk; se terminam em palavra funcional (`que`, `é`, `uma`…),
remover o ponto artificial e minusculizar a continuação.
**Evitar:** não fundir com o anterior (o fragmento costuma iniciar a frase
seguinte).

---

## E030 — Datas inválidas (frações) ficavam com dígitos

**Erro:** “13/75” virava “13 ou 75” com dígitos.
**Causa:** a regex de data protegia “13/75” e `_date` devolvia o texto original
quando dia/mês inválidos; os números não eram convertidos.
**Solução:** data inválida vira “treze dividido por setenta e cinco”.
**Evitar:** toda função de proteção deve devolver texto já normalizado, nunca
dígitos crus.

---

## E031 — Cache de `-5%` e `5%` colidiria

**Erro:** `sanitize_component("-5%")` removia o sinal e virava `5pct`; `"5%"`
também viraria `5pct`.
**Causa:** `.strip("._-")` removeu o hífen inicial.
**Solução:** prefixar `neg` quando o valor começa com `-`; `-5%` → `neg5pct` e
`+5%` → `p5pct`.
**Evitar:** nunca remover sinais de taxas/velocidades ao gerar nomes de pasta.

---

## E032 — Montagem exige que o build tenha gravado os `cache_key`

**Erro:** se você rodar `segment` e depois `assemble` sem `build`, a aula não
tem `cache_key`/áudio e a montagem falha com “Chunk sem áudio”.
**Causa:** a montagem lê os MP3 do cache; o `build` é quem sintetiza e grava as
chaves no JSON da aula.
**Solução:** rodar `build --project … --lesson …` antes de `assemble`; o build
com `--no-assemble` já deixa tudo pronto.
**Evitar:** o `assemble` calcula a chave a partir do texto como fallback, mas o
arquivo ainda precisa existir no cache.

---

## E033 — `loudnorm` e capítulos no M4B

**Observação:** o comando `ffmpeg -f ipod` com `-map_metadata`/`-map_chapters`
funcionou; a capa `mjpeg` foi embutida como `attached_pic` e os capítulos
aparecem em `ffprobe -show_chapters`.
**Cuidado:** `-map_metadata`/`-map_chapters` precisam apontar para o **índice**
do arquivo de capítulos (1 sem capa, 2 com capa). Se mudar a ordem dos `-i`,
ajuste os índices.

---

## E034 — Não rodar dois builds Edge em paralelo

**Risco:** dois processos com 3 conexões cada = 6 conexões simultâneas ao
serviço não oficial, aumentando 429/1006 e falhas em cascata.
**Regra:** um build por vez. Para paralelizar, aumente `--concurrency` no
máximo até 4, nunca dois processos.
**Sintoma:** `NoAudioReceived`/WebSocket 1006 em sequência; o cache preserva o
que já foi feito.

---

## E035 — Remoção de nota de rodapé comeu o “.2” de “Tabela6.2”

**Erro:** a legenda “Tabela6.2” virava “Tabela6.” e o áudio dizia “Tabela seis.”
**Causa:** a regex de nota de rodapé `([.!?])\s*\d{1,3}` casou com o `.2` de
“Tabela6.2”, interpretando como nota.
**Solução:** exigir que o sinal de pontuação **não** seja precedido por dígito:
`(?<!\d)([.!?"”’])\s*\d{1,3}...`.
**Evitar:** testar legendas com numeração decimal (`Tabela 6.2`, `Imagem 1.1`).

---

## E036 — Montagem do COM 150 estourou 30 min

**Erro:** `assemble --project com150` foi interrompido por timeout de 30 min
depois de montar S01–S05 e iniciar S06.
**Causa:** cada aula leva ~5–6 min (decodificar chunks, concatenar WAV,
loudnorm em duas passadas e encodar MP3/M4B); 7 aulas + livro completo passam
de 30 min.
**Solução:** `assemble_lesson` agora reaproveita `Sxx.mp3/.m4b/.srt/_norm.wav`
quando são mais novos que o JSON da aula; rerun retomou de S06/S07 e montou o
livro completo. Use timeout de 60 min para o primeiro build do COM.
**Evitar:** para livros longos, rode `assemble` em background ou por aula;
não mate o processo se os arquivos anteriores já existem — o skip evita
re-trabalho.

---

## E037 — Uvicorn quebra no `.exe` com `--noconsole`

**Erro:** o portátil iniciava e morria com
`AttributeError: 'NoneType' object has no attribute 'isatty'` em
`uvicorn/logging.py`.
**Causa:** em app windowed (`console=False`), `sys.stdout` e `sys.stderr` são
`None`; o logging do uvicorn chama `.isatty()`.
**Solução:** `launcher._ensure_streams()` redireciona ambos para
`logs/launcher.log` antes de criar o servidor.
**Evitar:** qualquer app Python windowed que use logging/uvicorn precisa de
streams válidos.

---

## E038 — FastAPI + Ruff B008

**Erro:** Ruff acusou `B008 Do not perform function call File in argument
defaults`.
**Causa:** o padrão clássico do FastAPI (`file: UploadFile = File(...)`).
**Solução:** usar `Annotated[UploadFile, File()]` e
`Annotated[str, Form()]`.
**Evitar:** prefira `Annotated` em projetos com Ruff ativo.

---

## E039 — Sumário virava capítulos no modo genérico

**Erro:** a detecção achou “Semana 2…7” no sumário do COM e criou capítulos
falsos; também pegou `S01` como capítulo.
**Causa:** títulos de sumário usam a mesma fonte; `S0x` parece capítulo.
**Solução:**
- ignorar páginas iniciais com muitos títulos (sumário);
- priorizar padrões fortes (`Semana`, `Capítulo`, `Parte`, `Aula`…);
- tratar `S0x` como subseção quando há padrões fortes;
- escolher o título com padrão na página, não o primeiro por posição.
**Evitar:** validar detecção nos PDFs reais e permitir edição manual.

---

## E040 — Título de metadados inútil

**Erro:** slug/título viravam `(anonymous)` ou um hash/uuid.
**Causa:** metadados do ReportLab/Word e nome do upload temporário.
**Solução:** ignorar títulos vazios, “anonymous”, “untitled”, “Microsoft Word”
e strings hex/uuid; usar o nome original do arquivo enviado.
**Evitar:** sempre ter fallback para o nome do arquivo.

---

## E041 — `relative_to(ROOT)` em PDF externo

**Erro:** manifest falhou com PDF temporário fora do repositório.
**Causa:** `project.pdf.relative_to(ROOT)` levanta `ValueError` quando o PDF
está em `%TEMP%`.
**Solução:** usar caminho relativo somente se `is_relative_to(ROOT)`; senão,
guardar o caminho absoluto.
**Evitar:** nunca assumir que a entrada está dentro da pasta do projeto.

---

## E042 — Caminho de config/web/ffmpeg no PyInstaller

**Observação:** o `.exe` usa `ROOT` = pasta do executável (dados/áudio) e
`RESOURCE_ROOT` = `_internal` (config/web). O ffmpeg/ffprobe foram copiados
para a pasta do `.exe` e são encontrados por `find_tool`.
**Evitar:** usar `Path(__file__)` para dados graváveis em app congelado; separe
recursos de dados.

---

## E043 — “Failed to fetch” no COM 150

**Sintoma:** ao soltar o PDF do COM 150 na interface, o navegador mostrou
`Failed to fetch` e as opções de capítulos nunca apareceram.
**Causa provável:** o servidor local não estava mais rodando (a janelinha do
app foi fechada) ou a aba era de uma instância antiga. A análise do COM 150
também leva ~46 s, o que parece travamento se não houver progresso.
**Solução:**
- upload em blocos com progresso real e tempo de análise;
- `GET /api/health` + banner “O programa não está respondendo” com botão
  **Tentar novamente**;
- instância única: um novo `.exe` abre a instância existente;
- aviso e confirmação ao fechar a janelinha;
- logs em `logs/app.log` e `logs/crash.log`.
**Evitar:** não usar `alert`/mensagem crua do navegador; traduzir falha de rede
em instrução acionável.

---

## E044 — Análise do COM 150 demorava ~100 s

**Causa:** `discover_pdf` abria o pdfplumber 2–3 vezes, chamava
`page.extract_text()` em todas as páginas e agrupava todos os caracteres para
procurar títulos.
**Solução:**
- uma única abertura do PDF para contagem e detecção;
- contagem de texto por `page.chars` em vez de `extract_text()`;
- filtrar caracteres por tamanho de fonte antes de agrupar linhas.
**Resultado:** ~46 s no COM 150, mantendo os 8 capítulos corretos.

---

## E045 — “Tudo” não era literal o suficiente

**Sintoma:** o usuário queria uma opção que narrasse realmente tudo, inclusive
números de página e cabeçalhos, e outra que removesse só o óbvio.
**Solução:** separar `all` (tudo útil, sem cabeçalho/página/link) de `raw`
(tudo literal) e expor os dois na interface.
**Evitar:** usar o mesmo nome “Tudo” para comportamentos diferentes.

---

## E046 — Smart App Control bloqueou o `.exe` do PyInstaller

**Sintoma:** `Start-Process` retornou “Uma política de Controle de Aplicativo
bloqueou este arquivo”; o `.exe` antigo continuava abrindo.
**Causa:** o Windows está com **Smart App Control** ativo. O binário novo do
PyInstaller não tem assinatura digital nem reputação; o antigo já era conhecido.
**Solução:** embalagem principal com o `pythonw.exe` assinado pela Python
Software Foundation (`packaging/build_python_portable.ps1`). O executável é
renomeado para `Pathway PDF TTS.exe`, carrega o runtime/dependências locais e
abre a GUI via `sitecustomize.py`. A versão PyInstaller fica como alternativa
para máquinas sem esse bloqueio.
**Evitar:** não prometer um `.exe` único e assinado sem certificado de code
signing; testar em máquina com Smart App Control ativo.

---

## E047 — Dezenas de janelas CMD durante a montagem

**Sintoma:** ao gerar os áudios, várias janelas de prompt piscavam e fechavam,
atrapalhando o uso do computador.
**Causa:** `ffmpeg`/`ffprobe` eram chamados com `subprocess.run` sem
`CREATE_NO_WINDOW`. Em app com `pythonw`/PyInstaller `console=False`, cada
chamada cria um console temporário.
**Solução:** `pdf_tts.audio.run_hidden()` centraliza a execução com
`CREATE_NO_WINDOW` + `STARTF_USESHOWWINDOW`; assemble, verify, doctor e ffprobe
usam essa função.
**Evitar:** nunca chamar ferramentas de console direto em app GUI; sempre usar o
helper.

---

## E048 — Abertura do app demora ~25 s (varredura de 31 portas)

**Sintoma:** duplo clique no `Pathway PDF TTS.exe`; a página só abre 24–25 s
depois, sem nenhuma janela nesse meio-tempo.
**Causa:** `_find_existing_instance()` testa as portas 8765–8795 com timeout de
0,8 s cada. Nesta máquina, 28 dessas portas dão **timeout** em vez de recusa
imediata, somando **22,6 s** (`total_scan_ms=22645`, medido com
`socket.settimeout(0.8)`). A partida do interpretador é 66–81 ms; o atraso é
todo da varredura.
**Solução:** pendente. Proposta: testar só a 8765 com `connect_ex` e timeout de
~50 ms; só varrer as demais se o `bind` falhar; abrir a janela Tk com “Abrindo…”
antes da varredura.
**Evitar:** não usar timeout longo em laço de portas; medir tempo de abertura
com `--health` e cronômetro a cada release.
**Medido de novo (26/11):** 31 s de partida fria nos dois pacotes (health 200),
env limpo; 2 s quando já há instância no ar.
**Resolvido em 0.3.1 (26/11):** o launcher guarda a última porta em
`cache/last-port.txt` e testa ela primeiro com timeout de 0,15 s, além de abrir
uma splash imediata; medido no pacote 0.3.1, splash em 0,37 / 1,34 / 1,41 /
2,40 s e health em 7,61 / 11,26 / 20,86 s (o pior caso foi a primeira abertura
após descompactar, com o Defender escaneando 6.933 arquivos).

---

## E049 — Cache do livro nunca é apagado; aviso de disco só em 200 MB

**Sintoma:** 4 páginas geram **30 MB** em `cache/auto_*`; o MKT 120 (113
páginas) chegou a **565 MB** em cache durante a montagem e nada é removido ao
concluir. O único aviso é `free < 200 MB`, no upload.
**Medição final (26/11, job completo de 1.499 chunks):** cache **2,4 GB**
(`work` 1,8 GB + `wav` 557 MB) + saída **409 MB** — pico ≈ 2,8 GB por livro.
**Causa:** não há limpeza de `cache/<projeto>/work` e `wav`; o `doctor` (mínimo
3 GB) só existe na CLI e a interface não o consulta.
**Solução:** pendente. Proposta: exigir no início `2 GB + 7 MB × páginas` e
mostrar na UI; botão “Limpar cache”; apagar `work/` e `wav/` ao concluir,
mantendo `state.db`.
**Evitar:** prometer “1 GB por livro” sem medir `du -sh cache` depois de um job
real.
**Resolvido em 0.3.1 (26/11):** análise e criação do job exigem
`0,5 GB + 20 MB × páginas` (mínimo 1 GB) e avisam com HTTP 507; há
`POST /api/cache/clean` e o `cache/<projeto>/wav` é apagado ao concluir.
Medido no pacote 0.3.1: a limpeza devolveu `freed_bytes=24713830`
(“23,6 MB”).

---

## E050 — Mensagem de PDF protegido em inglês

**Sintoma (medido 26/11):** `POST /api/analyze` responde **HTTP 400** com
`{"detail":"Não foi possível ler o PDF: File has not been decrypted"}` — a
segunda metade em inglês, exibida na faixa vermelha da UI, sem stack trace.
**Causa:** o texto da `FileNotDecryptedError` do `pypdf` vai direto para o
`detail` da API (`api.py`, tratamento do analyze).
**Solução:** pendente: mapear o erro para “Este PDF tem senha. Salve uma cópia
sem senha e tente de novo.”
**Evitar:** mensagem de erro da UI não deve depender do texto da exceção.
**Resolvido em 0.3.1 (26/11):** `FileNotDecryptedError` (e variações de
`password`/`not been decrypted`) passam por `_pdf_read_error` e viram “Este PDF
está protegido por senha…”; medido no pacote 0.3.1, o analyze de um PDF com
senha responde **HTTP 400** com a mensagem em pt-BR.

---

## E051 — Progresso da montagem preso em “S01”

**Sintoma:** com `S03.mp3`/`S03.m4b` já gravados, `/api/jobs` devolvia
`stage=montando current=1 total=9 message=S01` por mais de 10 minutos.
**Causa:** o contador e a mensagem do job não são atualizados durante o
`assemble`; só o índice inicial.
**Causa medida (26/11):** `jobs.py` grava só quando `current % 5 == 0` e ignora
mudança de mensagem com o mesmo `current` — na montagem o laço vai de 1 a 9, então
aparece **5/9 e congela**. Medido: preso em “montando 5/9” de 23:37 a 23:55
(18 min) num livro de 3 h 41 min.
**Solução:** pendente: atualizar `current`/`message` a cada seção concluída
(sem throttle na montagem) e “montando capítulo X de 9”.
**Evitar:** testar progresso com job real de 8 seções, não só com PDF de 4
páginas.
**Resolvido em 0.3.1 (26/11):** `_should_update()` grava sempre na etapa
`montando` (e quando a mensagem muda), então o contador avança a cada seção;
evidência em `tests/test_jobs.py::test_should_update_throttles_synthesis_but_not_assembly`,
dentro dos 76 testes verdes. Ainda falta medir num livro real de 8 seções.

---

## E052 — PDF escaneado: aviso certo, prefixo “ValueError:” só na API

**Sintoma (medido 26/11):** o analyze devolve três avisos em português
(“Este PDF não tem camada de texto…”, “Páginas sem texto: 1, 2, 3”, “Não
identifiquei capítulos…”) e a UI mostra uma faixa vermelha extra (“Este PDF não
tem texto extraível…”). O botão **Gerar áudios** fica **desabilitado**
(`updateGenerateState()`, `app.js:173-175`, porque `text_pages=0`). Chamando a
API direto, o job falha em ~1 s com `ValueError: Este PDF não tem camada de
texto. A v1 não consegue narrar PDFs escaneados; use um PDF com texto ou
aguarde o OCR.`
**Causa:** a validação existe em dois pontos; o prefixo técnico vem do
`str(exc)` no `message` do job.
**Solução:** pendente (cosmético): esconder o prefixo técnico na exibição e
remover o aviso duplicado.
**Evitar:** registrar o texto medido na tela; o relatório anterior afirmou que o
botão continuava ativo, e o código mostra o contrário.
**Resolvido em 0.3.1 (26/11):** o `message` do job passou por `_friendly_error`,
que devolve o `ValueError` sem o prefixo `ValueError:` (coberto por
`tests/test_jobs.py::test_friendly_error_hides_network_traceback`). O banner
duplicado da UI não foi tocado no T22 e segue como ajuste cosmético.

---

## E053 — Montagem interrompida não retoma e não avisa

**Sintoma:** às 23:57:32, no meio da montagem do S06 de um livro de 113 páginas,
o processo do app deixou de responder (`curl` → conexão recusada). `crash.log`
vazio, `launcher.log` termina em `[assemble] … S06…` sem traceback. O output
ficou com 18 arquivos (S06 só com `.mp3`), 118 MB; o cache de 1,3 GB permaneceu.
**Causa:** não determinada. Não há código de encerramento no launcher e não
consegui reproduzir; as hipóteses são janela fechada ou processo encerrado pelo
sistema.
**Solução:** pendente. O app precisa (1) detectar job interrompido ao abrir e
oferecer “continuar de onde parou” (o cache permite), (2) marcar o output como
incompleto, (3) registrar no log a hora e o motivo do encerramento.
**Evitar:** testar fechar a janela e desligar o app no meio de um job longo; hoje
o trabalho perdido não é recuperado automaticamente.
**Continua aberto em 0.3.1 (26/11):** ficou fora do escopo do T22 (que tratou
E048–E052 e E054); o pacote 0.3.1 ainda não retoma a montagem interrompida nem
marca o output como incompleto.

---

## E054 — `OSError 22` no tqdm quando o stdout herdado morre

**Sintoma (medido 26/11):** job `8bd666267acd` falhou com
`OSError: [Errno 22] Invalid argument` na criação do `tqdm`; a mensagem crua
chegou ao `message` do job.
**Pilha:** `build.py:130` (`tqdm(...)`) → `tqdm/std.py:447`
(`getattr(sys.stdout, 'flush', lambda: None)()`).
**Causa:** o app foi iniciado por um harness com `stdout` ligado a um pipe; o
harness terminou e o pipe fechou, mas `sys.stdout` continuou não-`None`. O
`_ensure_streams()` só substitui os streams quando eles são `None`, então o
`flush()` do tqdm bateu num handle inválido.
**Não é bug do aluno:** com o `.exe` aberto pelo Explorer (sem handles),
`sys.stdout` é `None`, o launcher aponta para `logs/launcher.log`, o tqdm grava
normalmente e a conversão de 4 páginas terminou em 20 s (job `d78ee2e434c9`,
`grep -c OSError launcher.log` = 0).
**Solução:** pendente (defensiva): testar `flush()` em `try/except` dentro de
`_ensure_streams` e/ou passar `file=<log>` ao `tqdm`; nunca exibir `OSError` cru.
**Evitar:** rodar job a partir de harness que fecha o pipe; testar sempre pelo
`.exe` com `Start-Process` sem redirecionamento.
**Resolvido em 0.3.1 (26/11):** `_ensure_streams()` testa `flush()` com
`try/except (OSError, ValueError)` e substitui o stream quebrado pelo
`logs/launcher.log`; no pacote 0.3.1 o job de 4 páginas terminou `done` em 41 s,
sem `OSError`.

---

## Modelo para novos registros

```markdown
## E0XX — Título curto

**Erro:** o que aconteceu.
**Causa:** por que aconteceu.
**Solução:** o que foi feito.
**Evitar:** regra/teste para não repetir.
```

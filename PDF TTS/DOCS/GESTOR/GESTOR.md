# P-07 · Pathway PDF TTS — caderno do gestor

**Estado:** 2026-12-02 · pacote 0.3.1 **re-verificado hoje** (`/api/health` 200 e `{"ok":true}`); o
erro “Failed to load Python DLL” era abrir o exe da pasta de trabalho `build\pdf_tts\` — o correto é
`dist\Pathway PDF TTS\Pathway PDF TTS.exe`.

**Perfil:** `pdf-tts` · **Repo:** `C:\MarlonScripts\1-Mini-Projetos\PDF TTS` (repo compartilhado
com outros mini-projetos — commit só por caminho explícito).

## O que é

App Windows que converte PDF do Pathway em audiolivro (MP3/M4B por semana, capítulos, SRT).
O Marlon quer enviar aos alunos um pacote que abre com duplo clique, sem Python instalado.

## Pacote para enviar

- Arquivo: `dist/Pathway-PDF-TTS-Windows.zip` — **131.109.370 bytes**
- SHA256: `9d37bd36504f7522be0b1c91375eda620137b26d086801e7c4646a854e0dbad3`
- Build: `packaging/build_python_portable.ps1` (exit 0, 26/11 11:09). CPython portátil assinado
  pela PSF + `.venv` + FFmpeg. `Pathway PDF TTS.exe` com assinatura **Valid**.
- O ZIP antigo de 19/11 (`Pathway-PDF-TTS-Windows-PyInstaller.zip`, 121.125.510 B) fica como
  legado; não é o que vai para os alunos.

## O que mudou desde a auditoria (T21 → T22/T22b)

- `6af6521` (T22): abertura com splash e fim da varredura de 31 portas; aviso de disco;
  mensagem pt-BR de PDF com senha; progresso da montagem; log de job em erro; PYTHONPATH de
  terceiros ignorado.
- `a4a1136` (T22b): cache limpo exibido em MB (antes `0,0 GB` para 24 MB).

## Medições de 26/11 (ZIP extraído em pasta limpa)

| O que | Resultado |
|---|---|
| janela “Abrindo…” | 0,37 / 1,34 / 1,41 / 2,40 s (4 aberturas) |
| `/api/health` 200 | 7,61 / 11,26 / **20,86** s — a de 20,9 s foi a 1ª após descompactar (Defender) |
| PDF 4 páginas → áudio | **41 s**, 10 arquivos, `completo.mp3` 171,4 s |
| `POST /api/cache/clean` | `freed_human = "23,6 MB"`, `output/` intacto |
| PDF com senha | HTTP 400 com instrução em português |
| segunda instância | detecta a primeira, avisa e não abre segundo servidor |
| `pytest` / `ruff` | 76 verdes / limpo |

Relatório completo: `briefs/2026-11-26-p07-relatorio-build-031.md`.

## Avisos que o LEIA-ME já traz

- **Precisa de internet** (vozes são do Edge TTS, na nuvem).
- **~3 GB livres** em disco; a primeira abertura após descompactar pode levar ~20 s.
- Aviso do **SmartScreen**: “Mais informações” → “Executar assim”.

## Pendências conhecidas

- **E053** (montagem interrompida não retoma) — fora do escopo do T22; não bloqueia o envio.
- **Não testado em máquina com Smart App Control ativo** — só o `python.exe` embutido é
  assinado; a regra do Marlon é não trocar a build principal por PyInstaller sem esse teste.
- **Não testado em PC sem Python e sem VC++** — `vcruntime140.dll` e `python311.dll` vão no
  pacote, mas não houve máquina virgem para provar.

## Sessão de 2026-12-02 — “Failed to load Python DLL”

- Sintoma trazido pelo DEV: `Failed to load Python DLL '...\build\pdf_tts\_internal\python311.dll'`
  (`Não foi possível encontrar o módulo especificado`). O exe em `build\pdf_tts\` é o **artefato
  intermediário** do PyInstaller; ele espera `_internal\`, que esse work dir não recebe — a
  distribuição fica em `dist\`. `build/` e `dist/` são gitignored.
- Pacote correto: `dist\Pathway PDF TTS\Pathway PDF TTS.exe` (pythonw assinado pela PSF,
  `Status: Valid`; o app entra por `sitecustomize.py`). Medido hoje pelo gestor: `/api/health` →
  **200** `{"ok":true,"app":"pathway-pdf-tts","version":"0.3.1"}`; `launcher.log` registra
  “servidor iniciado na porta 8765”.
- Contexto de máquina: o Smart App Control estava **enforçando** às 12:00
  (`VerifiedAndReputablePolicyState=1`; bloqueio do exe de `build\` às 12:01:35) e às 12:25 media
  **0x0** (desligado) — não fui eu quem alterou o valor. Com o estado 0, um `.pyd` **não assinado**
  (`pydantic_core`, `NotSigned`) carregou no pacote e nenhum evento CodeIntegrity 3077/3033/3118
  apareceu depois de 12:05.
- Continua **não testado com SAC enforçando**: a assinatura PSF cobre o runtime, mas não há prova
  em máquina com a política ligada — o aviso de pendência acima permanece.
- Ação para o DEV: abrir somente `dist\Pathway PDF TTS\Pathway PDF TTS.exe`; a pasta `build\` é
  descartável e não é executável.

## Distribuição e Smart App Control — como “passar” (pesquisa de 02/12)

**Como o SAC decide** (FAQ oficial da Microsoft): ele manda hash/assinatura do binário para a
nuvem (Intelligent Security Graph). Se a nuvem prevê “seguro” → roda; “malicioso/PUA” → bloqueia;
se **não consegue prever** → só roda com **assinatura válida de CA confiável**; sem assinatura →
bloqueia. Ele avalia **cada binário no carregamento** (exe, DLL, `.pyd` — não só o exe principal) e
**não existe allowlist por app, “executar assim” nem submissão para entrar na lista**. A Microsoft
respondeu explicitamente que **não aceita** pedidos de “known list” de desenvolvedores.

**No pacote atual:** `pythonw.exe`, `python311.dll` e a stdlib são assinados pela PSF → passam.
Os `.pyd` de terceiros em `Lib/site-packages` e `ffmpeg.exe`/`ffprobe.exe` **não** são assinados →
dependem da reputação na nuvem. Reputação é por hash de arquivo e global (mesmo arquivo, mesmo
veredito em qualquer máquina), mas o veredito pode mudar com o tempo. Conclusão: a única previsão
confiável é **rodar o pacote com o SAC enforçando** — não testado até hoje.

**Três caminhos, na ordem de custo:**

1. **Testar sob SAC** antes de enviar: numa VM Windows 11 nova (ou máquina com SAC ligado), rodar o
   fluxo completo — abrir, PDF → áudio, exportar — e ler CodeIntegrity 3077/3078. Se passar limpo, a
   mesma build tende a passar nos alunos; se bloquear, o arquivo culpado está nomeado no evento.
   *Não recomendo ligar o SAC na máquina do DEV só para testar:* os docs da Microsoft se contradizem
   sobre a volta (FAQ diz que religar/desligar é suportado em builds recentes; o artigo de developer
   ainda diz que a troca pelo painel é one-way fora do modo Evaluation).
2. **Assinar tudo que o SAC carrega** com certificado de CA confiável (autoassinado não serve; o doc
   oficial aceita RSA e ECC): no Brasil, OV/EV com token físico (custo de centenas de dólares/ano,
   varia por CA). Microsoft **Artifact Signing** (~US$ 9,99/mês, sem token) é o caminho barato, mas a
   validação de identidade hoje cobre organizações de uma lista de países que **não inclui o Brasil**
   (pessoa física só EUA/Canadá) — conferir elegibilidade no cadastro. Assinar `.pyd` de terceiros é
   atestado do distribuidor e precisa ser refeito a cada atualização de dependência — pesado para
   um pacote de curso.
3. **Instruir o aluno a desligar o SAC** (e religar depois): é o único override que existe, e o SAC
   só existe no Windows 11 (Windows 10 não tem). O LEIA-ME ainda não traz essa seção.

**Recomendação para o envio atual:** caminho 3 no LEIA-ME + um teste no caminho 1 se houver como
(VM), porque assinar dezenas de binários de terceiros por ano é desproporcional para uma turma
pequena. Se a distribuição crescer, aí o caminho 2 se paga.

**SmartScreen ≠ SAC:** o SmartScreen (“O Windows protegeu seu PC”) tem “Mais informações →
Executar assim”, e o LEIA-ME já cobre; o SAC não tem override.

Fontes: FAQ oficial (`support.microsoft.com` → Smart App Control FAQ); Microsoft Learn “Sign your
app for Smart App Control compliance”, “Test your app with Smart App Control” (política audit
NoISG) e “Artifact Signing” (preço/elegibilidade); Defender XDR developer FAQ (recusa de “known
list”).

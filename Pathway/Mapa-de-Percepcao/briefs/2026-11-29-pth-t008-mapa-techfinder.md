# Brief — T-PTH-008 · Mapa da S03 corrigido (Tech Finder × Claude × Repomix)

**Data:** 2026-11-29 · **Emissor:** GESTOR-PTH · **Executor:** OpenCode
**Projeto:** `C:\MarlonScripts\1-Mini-Projetos\Pathway\Mapa-de-Percepcao`
**Contexto:** a S03 foi devolvida: o mapa precisa da marca da Semana 1 (**Tech Finder**)
+ **dois concorrentes reais**. O Marlon passou os dados. Este é o conjunto novo, com
**um mapa só** (a atividade pede um). Leia `AGENTS.md`.

## 1. DADOS EXATOS (não invente nada)

Pasta nova: `conjuntos/2026-11-29-techfinder-claude-repomix/`
Arquivo: `entrada.json`, com **um** mapa:

- `id`: `01-utilidade-funcoes-pagas`
- `titulo`: `Mapa de Percepção de Utilidade Gratuita vs. Funções Pagas`
- `horizontal`: `negativo` = `Utilidade Gratuita Baixa`, `positivo` = `Utilidade Gratuita Alta`
- `vertical`: `negativo` = `Poucas Funções Pagas`, `positivo` = `Muitas Funções Pagas`
- **sem `inverter`** (as duas notas são "quanto", não preço)
- pontos (notas 0–10, escala atual):
  - `Tech Finder - FileFuse.exe` — `x: 8`, `y: 9`, cor `#8ED7F3`
  - `Claude` — `x: 2`, `y: 10`, cor `#CBA3E9`
  - `Repomix` — `x: 9`, `y: 9`, cor `#A9E5A2`

## 2. O QUE FAZER

1. Criar a pasta e o `entrada.json` acima (UTF-8, estrutura igual à do conjunto arquivado).
2. Rodar, na pasta do projeto:

   ```
   .\.venv\Scripts\python.exe src\mapa_percepcao.py --entrada conjuntos\2026-11-29-techfinder-claude-repomix\entrada.json --saida conjuntos\2026-11-29-techfinder-claude-repomix\saida
   ```

3. **Não altere `src/mapa_percepcao.py`** nem o conjunto arquivado. O gerador já tem
   tudo o que este mapa precisa (escala 0–10, bolha 2,0, contorno branco, eixo
   horizontal estendido, nomes com halo e deslocamento anti-colisão).

## 3. CRITÉRIO DE ACEITE (prove com comando e saída)

1. Execução exit 0, imprime 2 caminhos (PNG + SVG).
2. `saida/` com **1 PNG 2400×1600** (canto branco) + **1 SVG**.
3. Duas execuções → md5 idêntico nos 2 arquivos.
4. Posições efetivas conferidas: Tech Finder `(8,9)`, Claude `(2,10)`, Repomix `(9,9)`.
5. Nomes dentro das próprias bolhas e sem cruzar; Tech Finder × Repomix ficam a 1
   unidade (sobreposição esperada) e o contorno branco tem de separar as duas.
6. Nenhuma bolha em cima das quatro pontas do eixo; título com folga; margens de
   conteúdo ≥ 60 px.
7. `git status --short` só com o conjunto novo (fora os untracked antigos do repo).
8. Commit assinado, caminhos explícitos:
   `git -c user.name="EXECUTOR-PTH" -c user.email="pth@2gestor.local" commit -m "feat(pathway-mapa): conjunto S03 com Tech Finder, Claude e Repomix (utilidade gratuita x funções pagas)" -- conjuntos/2026-11-29-techfinder-claude-repomix`

## 4. RELATÓRIO

`briefs/2026-11-29-pth-t008-relatorio.md` com os campos de sempre
(`RESULTADO / status / arquivos_alterados / comandos_executados / evidencia /
nao_testado / riscos / proximo_passo / Onde está registrado`).

## 5. RESTRIÇÕES

- Não toque em `src/`, `DOCS/`, `README.md`, `AGENTS.md`, no conjunto arquivado nem
  em outros projetos.
- Sem `push`, sem instalação. Se algo contradisser o brief, pare e reporte.

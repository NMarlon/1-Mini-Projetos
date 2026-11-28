# Brief — T-PTH-001 · Gerador de Mapas de Percepção (teste)

**Data:** 2026-11-28 · **Emissor:** GESTOR-PTH · **Executor:** OpenCode
**Projeto:** `C:\MarlonScripts\1-Mini-Projetos\Pathway\Mapa-de-Percepcao`
**Antes de começar:** leia `AGENTS.md` desta pasta. Ele vale junto com este brief.

---

## 1. CONTEXTO JÁ VERIFICADO (não re-investigue)

- Windows 11; `python` no PATH é **3.11.9**; **matplotlib NÃO está instalado** no Python
  global (Pillow 13.0.0 sim). O projeto precisa do próprio `.venv`.
- O projeto vive dentro do repo git `C:\MarlonScripts\1-Mini-Projetos` (branch `main`).
  Mexa **somente** em `Pathway\Mapa-de-Percepcao\`.
- Gabarito visual: `briefs\refs\referencia-quadrantes.png` (print enviado pelo Marlon).
  O desenho tem de ficar **quase idêntico** ao dele.
- Contexto acadêmico: MKT 120, S03, parte B — o mapa de percepção do plano de marketing
  pede a própria marca + pelo menos dois concorrentes. O teste usa dados de exemplo;
  não invente marca real nem nota.
- O Marlon vai entregar depois os nomes reais e as coordenadas exatas de cada ponto.
  Por isso o gerador é **data-driven**: `dados/entrada.json` é a fonte única.

## 2. OBJETIVO (um só)

Criar `src/mapa_percepcao.py`, que lê `dados/entrada.json` e grava, para cada mapa, um
**PNG 2400×1800** e um **SVG** em `saida/`, no estilo do gabarito. Nada além disso.

## 3. DADOS — `dados/entrada.json`

Estrutura (UTF-8). Coordenadas **assinadas, -10 a +10**, centro 0. `x` = horizontal,
`y` = vertical. O mapa declara os rótulos; o código não decide semântica.

```json
{
  "mapas": [
    {
      "id": "01-preco-qualidade",
      "titulo": "Mapa de Percepção de Preço vs. Qualidade",
      "horizontal": { "negativo": "Qualidade Baixa", "positivo": "Qualidade Alta" },
      "vertical":   { "negativo": "Preço Baixo",     "positivo": "Preço Alto" },
      "pontos": [
        { "nome": "Empresa A", "x": 7,  "y": 7  },
        { "nome": "Empresa C", "x": -3, "y": 3  },
        { "nome": "Empresa B", "x": -8, "y": -8 }
      ]
    }
  ]
}
```

- Campo opcional `cor` (hex) por ponto; se ausente, o script usa a paleta na ordem.
- Campo opcional `tamanho` (float, default `1.0`) multiplica o diâmetro da bolha.
- O arquivo final tem **6 mapas**, nesta ordem:

| id | título | horizontal (neg→pos) | vertical (neg→pos) |
|---|---|---|---|
| `01-preco-qualidade` | Mapa de Percepção de Preço vs. Qualidade | Qualidade Baixa / Qualidade Alta | Preço Baixo / Preço Alto |
| `02-funcionalidade-preco` | Mapa de Percepção de Funcionalidade vs. Preço | Funcionalidade Baixa / Funcionalidade Alta | Preço Baixo / Preço Alto |
| `03-preco-desempenho` | Mapa de Percepção de Preço vs. Desempenho | Preço Baixo / Preço Alto | Desempenho Baixo / Desempenho Alto |
| `04-preco-seguranca` | Mapa de Percepção de Preço vs. Segurança e Confiabilidade | Preço Baixo / Preço Alto | Segurança Baixa / Segurança Alta |
| `05-utilidade-funcoes` | Mapa de Percepção de Utilidade Gratuita vs. Funções Pagas | Utilidade Gratuita Baixa / Utilidade Gratuita Alta | Poucas Funções Pagas / Muitas Funções Pagas |
| `06-visual-desempenho` | Mapa de Percepção de Visual vs. Desempenho | Visual Fraco / Visual Forte | Desempenho Baixo / Desempenho Alto |

- **Mapa 1:** use exatamente os 3 pontos do exemplo acima (nomes e números do Marlon).
- **Mapas 2–6:** 4 pontos cada, nomes `Empresa A`…`Empresa D`, coordenadas **geradas
  uma vez** (seed fixa 42), uniformes em -9..9, sem par de pontos mais próximo que 1,5,
  e nenhum a menos de 1,0 do centro; arredonde para 1 casa. Depois de gravadas no JSON,
  os valores são fixos — o script **não** sorteia em tempo de execução.

## 4. ESTILO — quase idêntico ao gabarito

- Canvas **12×9 in a 200 dpi = 2400×1800 px**, fundo branco, **sem moldura, sem grade,
  sem números, sem ticks**.
- Dois eixos pretos finos (`lw` entre 1,5 e 2), cruzando no centro (0,0), com
  **ponta de seta nas quatro extremidades** apontando para fora. Área de dados
  -10,5..+10,5 nos dois eixos, `aspect` igual.
- Rótulos dos polos **em negrito, pretos, ~13 pt**, posicionados **fora** das pontas das
  setas: topo (`Preço Alto`), base (`Preço Baixo`), esquerda (`Qualidade Baixa`,
  alinhado à direita), direita (`Qualidade Alta`, alinhado à esquerda). Nenhum texto
  pode ser cortado pela borda da imagem (margem ≥ 20 px).
- Bolhas: círculos preenchidos, **sem borda**, cores pastéis como no gabarito —
  sugestionadas: `#8ED7F3` (azul-claro, Empresa A), `#F7B99C` (salmão, Empresa C),
  `#CBA3E9` (lilás, Empresa B), `#A9E5A2`, `#F3E38B`, `#F4AFC8`, `#9FC7E8`.
  Diâmetro padrão ≈ **4,6 unidades de dados** (≈ 22% da largura do eixo), igual para
  todos; escala pelo campo `tamanho`.
- Nome **dentro** da bolha, centralizado, cor `#333333`, ~11 pt, quebrando em até
  **2 linhas** quando houver espaço no nome (no gabarito: “Empresa” em cima, “A” embaixo).
  Texto nunca sai do círculo; ponto próximo da borda continua inteiro no canvas.
- Título **abaixo** do gráfico, centralizado, **negrito ~15 pt**, cor `#222222`.
- Fonte: DejaVu Sans (vem com o matplotlib) — não baixe fonte externa.
- Um arquivo por mapa: `saida/01-preco-qualidade.png` e `.svg`, etc. `savefig` **sem**
  `bbox_inches='tight'`, para o PNG sair exatamente 2400×1800.

## 5. ARQUIVOS A CRIAR

```
src/mapa_percepcao.py      # CLI: --entrada e --saida com defaults dados/entrada.json e saida/
dados/entrada.json         # estrutura da seção 3, 6 mapas
requirements.txt           # matplotlib==<versão instalada> (uma linha)
.gitignore                 # .venv/  __pycache__/  *.pyc  logs/
saida/*.png e *.svg        # 6 + 6, gerados pela execução de aceite
briefs/2026-11-28-pth-t001-relatorio.md   # relatório final (seção 8)
```

O script imprime, uma por linha, o caminho de cada arquivo gravado, e sai 0. Em erro,
mensagem clara e código diferente de 0.

## 6. AMBIENTE

- Na pasta do projeto: `python -m venv .venv` e
  `.venv\Scripts\python.exe -m pip install matplotlib`.
- **Proibido instalar no Python global.** Proibido Playwright/navegador. Sem rede além
  do pip.
- Se a instalação do matplotlib falhar de forma persistente, **pare e reporte** — não
  troque de biblioteca por conta própria.

## 7. RESTRIÇÕES

- Só toque em `Pathway\Mapa-de-Percepcao\`. Não abra, não edite e não commite outros
  projetos do repo (PDF TTS, Reconhecedor, etc.).
- Não faça `push`, não crie remote, não altere `.git/config`.
- Não crie UI, HTML, servidor, banco ou agendador.
- Não invente empresa, nota, depoimento, logo. Placeholder é `Empresa A..D`.
- Se algum fato contradisser este brief, **pare e reporte** em vez de “ajustar”.

## 8. CRITÉRIO DE ACEITE (prove com comando e saída)

1. `.venv\Scripts\python.exe src\mapa_percepcao.py` → exit 0 e imprime os 12 caminhos.
2. `saida\` tem exatamente **6 PNG**, todos **2400×1800** e fundo branco
   (prova com PIL: `Image.open(p).size` e pixel do canto `(255,255,255)`), e 6 SVG.
3. Rodar **duas vezes**: os **md5 dos 6 PNG são idênticos** entre as execuções
   (`certutil -hashfile <png> MD5` ou hashlib no próprio venv). SVG não precisa bater byte.
4. `dados\entrada.json` válido: 6 mapas; mapa 1 com exatamente os 3 pontos do exemplo
   (A 7,7 · C -3,3 · B -8,-8); demais com 4 pontos, todos os `x`/`y` em -10..10.
5. Conferir o mapa 1 contra o gabarito nos itens nomeados da seção 4. Se algo não bater
   (seta faltando, texto cortado, bolha fora do canvas), consertar antes de fechar.
6. `git status --short` no repo: nenhuma alteração fora de `Pathway/Mapa-de-Percepcao/`.
7. Commit assinado, caminhos explícitos:
   `git -c user.name="EXECUTOR-PTH" -c user.email="pth@2gestor.local" commit -m "feat(pathway-mapa): gerador de mapas de percepção e teste com 6 pares" -- <caminhos>`
   e reporte o hash.

## 9. RELATÓRIO (arquivo, não só stdout)

Grave `briefs/2026-11-28-pth-t001-relatorio.md` com os campos:

```
RESULTADO (uma frase)
status: CONCLUÍDO | EM_ANDAMENTO | BLOQUEADO
arquivos_alterados (um por linha)
comandos_executados (literais)
evidencia (saída crua dos checks: tamanhos, md5, contagem)
nao_testado
riscos
proximo_passo
Onde está registrado: briefs/2026-11-28-pth-t001-relatorio.md
```

E na resposta final ao gestor, cole o mesmo em cinco campos da M-026 + `Onde está registrado`.

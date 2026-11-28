# Brief — T-PTH-006 · Setas fora das bolhas e linha de eixo limpa

**Data:** 2026-11-28 · **Emissor:** GESTOR-PTH · **Executor:** OpenCode
**Projeto:** `C:\MarlonScripts\1-Mini-Projetos\Pathway\Mapa-de-Percepcao`
**Depende de:** T-PTH-005 (commit `b0685b2`). **Correção final.**

## 1. CONTEXTO JÁ VERIFICADO (não re-investigue)

Parecer visual independente na versão T-005 (4 pontas existem, contorno e título OK):
- **02:** MitAi em x=9 fica a exatamente 1 unidade da ponta direita (x=10); a bolha
  (r=1) encosta na ponta e a cabeça da seta é desenhada **dentro** do lilás.
- **03:** idem do lado esquerdo (MitAi em x=1; ponta em x=0).
- **01/02/03:** MitAi está em y=5, então o eixo horizontal atravessa a bolha e o halo
  branco do nome abre um vão na linha.
- O resto está bom: contorno branco funcionando, título com 56 px, nomes legíveis.

## 2. MUDANÇAS EXATAS

1. **Eixo horizontal estendido:** as duas setas do eixo horizontal passam a ir de
   **-0,8 a 10,8** (a ponta fica 0,8 unidade além de 0 e de 10; o cruzamento continua
   em (5,5) e o eixo vertical continua 0..10, porque nenhuma bolha chega perto das
   pontas dele). Mova só os rótulos dos polos horizontais para logo após as novas
   pontas (folga de 15–25 px). Nada muda nos rótulos verticais.
2. **Bolhas acima da linha do eixo** (`zorder` da bolha > `zorder` do eixo): onde uma
   bolha está em cima do eixo (MitAi em y=5), a linha passa **por trás** do disco —
   o disco fica limpo, sem traço atravessando o nome, e a linha reaparece nas bordas.
   Os nomes continuam acima de tudo, com o halo branco (inofensivo agora).
3. **Nada mais muda:** diâmetro 2,0 unidades, contorno branco 2 pt, escala 0–10,
   canvas 2400×1600, área de dados 5,2 in, título 20 pt, dados/textos/cores/ids.

## 3. CRITÉRIO DE ACEITE (prove com comando e saída)

1. Geração: exit 0, 10 caminhos; 5 PNG 2400×1600 + 5 SVG; duas execuções → md5
   idêntico nos 10 arquivos.
2. **20/20 pontas com tinta preta e sem bolha em cima:** em cada ponta, o pixel a
   ±4 px é escuro; e nenhum pixel de cor de bolha dentro de 10 px da ponta.
   Cole a tabela (4 pontas × 5 mapas).
3. **Linha do eixo limpa:** fora das bolhas, o eixo horizontal é contínuo (sem vão
   branco); onde a bolha cobre, a linha desaparece atrás do disco e reaparece na
   borda. Prove com uma varredura de y=5 (pixels escuros) nos trechos fora das bolhas.
4. Folga bolha × título ≥ 50 px; margem inferior do título ≥ 60 px; margem lateral
   dos rótulos horizontais ≥ 60 px (mapa 04 é o mais apertado).
5. Nomes sem interseção e dentro da própria bolha; bolha não cobre rótulo de polo.
6. Posições efetivas dos pontos e `dados/entrada.json` inalterados.
7. Commit assinado, caminhos explícitos:
   `git -c user.name="EXECUTOR-PTH" -c user.email="pth@2gestor.local" commit -m "fix(pathway-mapa): eixo horizontal estendido e bolhas acima da linha" -- <caminhos>`

## 4. RELATÓRIO

`briefs/2026-11-28-pth-t006-relatorio.md`, campos de sempre + tabelas dos itens 2–4.

## 5. RESTRIÇÕES

- Só `src/mapa_percepcao.py`, `saida/` e o relatório. **Não** altere
  `dados/entrada.json`, `DOCS/`, `README.md`, `AGENTS.md`, outros projetos.
- Sem `push`, sem instalação. Se algo contradisser o brief, pare e reporte.

# Relatório — T-PTH-001 · Gerador de Mapas de Percepção

**Data:** 2026-11-28 · **Emissor:** GESTOR-PTH · **Executor:** OpenCode
**Brief:** `briefs/2026-11-28-pth-t001-mapa-percepcao-teste.md`

## RESULTADO

Gerador `src/mapa_percepcao.py` criado e executado: lê `dados/entrada.json` e grava 6 PNG 2400×1800 (fundo branco) + 6 SVG em `saida/`, com md5 dos PNG idêntico entre duas execuções.

**status:** CONCLUÍDO

## arquivos_alterados

- `.gitignore` (novo)
- `requirements.txt` (novo)
- `dados/entrada.json` (novo)
- `src/mapa_percepcao.py` (novo)
- `saida/01-preco-qualidade.png` (novo)
- `saida/01-preco-qualidade.svg` (novo)
- `saida/02-funcionalidade-preco.png` (novo)
- `saida/02-funcionalidade-preco.svg` (novo)
- `saida/03-preco-desempenho.png` (novo)
- `saida/03-preco-desempenho.svg` (novo)
- `saida/04-preco-seguranca.png` (novo)
- `saida/04-preco-seguranca.svg` (novo)
- `saida/05-utilidade-funcoes.png` (novo)
- `saida/05-utilidade-funcoes.svg` (novo)
- `saida/06-visual-desempenho.png` (novo)
- `saida/06-visual-desempenho.svg` (novo)
- `briefs/2026-11-28-pth-t001-relatorio.md` (novo)

## comandos_executados

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install matplotlib
.\.venv\Scripts\python.exe src\mapa_percepcao.py
.\.venv\Scripts\python.exe -m py_compile src\mapa_percepcao.py
```

Verificação de determinismo (duas execuções completas do gerador, md5 via hashlib no venv):

```powershell
$run1 = & { .\.venv\Scripts\python.exe -c "import hashlib,pathlib; [print(p.name, hashlib.md5(p.read_bytes()).hexdigest()) for p in sorted(pathlib.Path('saida').glob('*.png'))]" }
.\.venv\Scripts\python.exe src\mapa_percepcao.py
$run2 = & { .\.venv\Scripts\python.exe -c "import hashlib,pathlib; [print(p.name, hashlib.md5(p.read_bytes()).hexdigest()) for p in sorted(pathlib.Path('saida').glob('*.png'))]" }
Compare-Object $run1 $run2
```

## evidencia

Saída literal do gerador (exit 0):

```text
saida\01-preco-qualidade.png
saida\01-preco-qualidade.svg
saida\02-funcionalidade-preco.png
saida\02-funcionalidade-preco.svg
saida\03-preco-desempenho.png
saida\03-preco-desempenho.svg
saida\04-preco-seguranca.png
saida\04-preco-seguranca.svg
saida\05-utilidade-funcoes.png
saida\05-utilidade-funcoes.svg
saida\06-visual-desempenho.png
saida\06-visual-desempenho.svg
exit=0
```

Contagem e propriedades dos PNG (PIL, canto `(0,0)` e margem do conteúdo até a borda):

```text
contagem: 6 PNG / 6 SVG
01-preco-qualidade.png: size=(2400, 1800) canto(0,0)=(255, 255, 255) margens=(208, 196, 238, 67)
02-funcionalidade-preco.png: size=(2400, 1800) canto(0,0)=(255, 255, 255) margens=(107, 196, 136, 67)
03-preco-desempenho.png: size=(2400, 1800) canto(0,0)=(255, 255, 255) margens=(300, 196, 327, 67)
04-preco-seguranca.png: size=(2400, 1800) canto(0,0)=(255, 255, 255) margens=(300, 196, 327, 67)
05-utilidade-funcoes.png: size=(2400, 1800) canto(0,0)=(255, 255, 255) margens=(52, 194, 80, 67)
06-visual-desempenho.png: size=(2400, 1800) canto(0,0)=(255, 255, 255) margens=(288, 196, 293, 67)
```

SVG: `width="864pt" height="648pt" viewBox="0 0 864 648"` (12×9 in), 6 arquivos.

MD5 das duas execuções (idênticos 6/6):

```text
01-preco-qualidade.png dc1a442dc453c172fcbb97e89e870fac
02-funcionalidade-preco.png 871429ac042bd228f2c0aab2ef2f1434
03-preco-desempenho.png 3a5e89d179a0d525dc8bbd26179e6d67
04-preco-seguranca.png ad88970b1075682ced4a2471f09fb1ff
05-utilidade-funcoes.png 5b662d657a94f1c673af2ffe3aab56f3
06-visual-desempenho.png 55647eef476f65fd1e60c6d8780f95bc
```

JSON validado:

```text
mapas: 6
01-preco-qualidade 3 [('Empresa A', 7, 7), ('Empresa C', -3, 3), ('Empresa B', -8, -8)]
02-funcionalidade-preco 4 [('Empresa A', -4.0, -5.0), ('Empresa B', 4.3, 3.2), ('Empresa C', 7.1, -7.4), ('Empresa D', -5.9, 4.1)]
03-preco-desempenho 4 [('Empresa A', 6.2, 5.0), ('Empresa B', -3.3, -4.2), ('Empresa C', 6.8, -3.3), ('Empresa D', -8.8, 4.0)]
04-preco-seguranca 4 [('Empresa A', 6.8, -4.3), ('Empresa B', 7.4, 6.7), ('Empresa C', -9.0, -3.2), ('Empresa D', -8.6, 7.7)]
05-utilidade-funcoes 4 [('Empresa A', 6.8, 6.0), ('Empresa B', -7.8, 4.7), ('Empresa C', 4.8, -6.7), ('Empresa D', -5.4, -3.4)]
06-visual-desempenho 4 [('Empresa A', -6.8, -5.0), ('Empresa B', -4.9, 7.3), ('Empresa C', 6.5, -7.7), ('Empresa D', 4.1, 3.1)]
JSON: 6 mapas, mapa 1 exato, mapas 2-6 com 4 pontos, coords em -10..10 -> OK
```

Mapa 1 conferido visualmente contra o gabarito: eixos finos com quatro setas, rótulos em negrito fora das pontas (esquerda alinhada à direita, direita à esquerda), bolhas pastéis A azul / C salmão / B lilás, nome em duas linhas dentro da bolha, título em negrito abaixo. Nenhum texto cortado (menor margem medida: 52 px).

## nao_testado

- Impressão/colagem no `.docx` e visualização do SVG em outros programas.
- Nomes e coordenadas reais (não fornecidos; o teste usa `Empresa A..D`).
- Determinismo byte a byte do SVG (não exigido; só o PNG foi verificado).
- Comparação visual dos mapas 2–6 com um gabarito (só o mapa 1 tem referência).

## riscos

- Mapas 2–6: a geração única com `seed 42` aplicou folgas extras além do mínimo do brief (|x| e |y| entre 2,8 e 7,7; separação entre pontos ≥ 4,7) para que bolhas não cruzem eixos/rótulos nem se sobreponham. Os valores finais estão fixos no JSON; o gerador não sorteia em tempo de execução.
- Dados reais futuros podem gerar bolhas sobrepostas ou em cima de rótulos; o desenho não reposiciona elementos (fora do escopo). O texto é reduzido automaticamente, até 6 pt, para não sair do círculo.
- MD5 só é estável com a mesma versão de matplotlib (fixada em `requirements.txt`: 3.11.2).
- O `PYTHONPATH` do shell desta máquina aponta para outro Python; o script descarta `site-packages` externos ao `.venv` antes de importar matplotlib, para rodar com o comando literal do brief.

## proximo_passo

Marlon entrega os nomes reais (Tech Finder + concorrentes) e as coordenadas; basta substituir `dados/entrada.json` e rodar `.\.venv\Scripts\python.exe src\mapa_percepcao.py`. Nenhuma mudança de código é necessária.

Onde está registrado: `briefs/2026-11-28-pth-t001-relatorio.md`

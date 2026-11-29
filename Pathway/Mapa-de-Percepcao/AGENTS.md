# AGENTS.md — Pathway / Mapa de Percepção

Mini-projeto de apoio ao Pathway (MKT 120, S03 — parte B: Mapa de Percepção).
Transforma notas por atributo em mapas de quadrantes (PNG + SVG), no estilo do
gabarito em `briefs/refs/referencia-quadrantes.png`.

## Papéis

- **Gestor:** briefa, mede a entrega e commita a documentação (identidade `GESTOR-PTH`).
- **Executor (OpenCode):** escreve o código e os dados, a partir do brief em `briefs/`.
- Um escritor por vez.

## Regras

1. `conjuntos/<pasta>/entrada.json` é a **fonte única** dos pontos. O gerador não
   inventa nada.
2. Coordenadas de **0 a 10**, centro no 5: primeiro número = x (horizontal),
   segundo = y (vertical). O mapa diz qual atributo é horizontal e qual é vertical;
   `"inverter": true` num eixo indica que a nota alta vale o polo negativo
   (hoje, o preço: nota 10 = mais acessível).
3. Nunca inventar empresa real, nota ou depoimento. Placeholders só quando o Marlon
   pedir; os nomes e as notas vêm dele.
4. Rodar sempre no venv do projeto: `.venv\Scripts\python.exe`.
5. Saída em `conjuntos/<pasta>/saida/`: um PNG (2400×1600) e um SVG por mapa, nome `NN-id`.
6. Commit por caminho explícito, assinado por agente. Nunca `push`.
7. Este projeto pode virar ferramenta de colegas do Pathway: nada de dado pessoal,
   nada de chave, nada de rede.

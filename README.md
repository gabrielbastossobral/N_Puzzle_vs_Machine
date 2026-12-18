# N-Puzzle: monte o caracol antes da IA

**[Jogar agora](https://n-puzzle-r9ma.onrender.com/)** (a primeira visita pode levar cerca de um minuto,
enquanto o servidor acorda)

Um jogo de deslizar peças em que você corre contra uma busca A\* escrita em
Python puro. Abaixo do duelo, uma tabela mostra cinco buscas resolvendo o mesmo
tabuleiro, para comparar quanto cada uma precisa explorar.

Aqui, "IA" é busca heurística clássica, não aprendizado de máquina.

## Rodar

Precisa de Python 3.13+.

**Windows**, sem `make`: dê dois cliques em `jogar.bat` ou rode no terminal:

```powershell
.\jogar.bat
```

Depois da primeira execução, a linha de comando fica disponível assim:

```powershell
.venv\Scripts\python main.py examples/3-enunciado.txt -H linear
```

**Linux e macOS**, com `make`:

```sh
make web     # http://localhost:8000
make test
make run ARGS="examples/3-enunciado.txt -H linear"
make run ARGS="-s 5 -a greedy --seed 1 --quiet"
```

`python main.py --help` lista todas as opções da linha de comando.

## Como funciona

As quatro estratégias são o mesmo algoritmo com pesos diferentes em
`f = peso_g · g + peso_h · h`, em que `g` são os movimentos feitos, `h` é a
estimativa do que falta e `f` é a estimativa total.

| Estratégia | Equação | Garantia |
|---|---|---|
| `uniform` | g | caminho mínimo, explorando às cegas |
| `astar` | g + h | caminho mínimo |
| `weighted` | g + 2h | no máximo o dobro do mínimo |
| `greedy` | h | nenhuma, mas é a mais rápida |

**Heurísticas.** Todas são admissíveis, ou seja, nunca superestimam. Os testes
conferem isso contra a distância exata dos 181.440 estados 3×3.

- `misplaced`: cada peça fora do lugar precisa se mover ao menos uma vez.
- `manhattan`: cada movimento aproxima uma única peça em no máximo uma casa.
- `linear`: Manhattan, mais 2 movimentos para cada peça que precisa sair da sua
  linha ou coluna para outra passar.

**Estruturas de dados.**

- Estado em `bytes` até 16×16: hash rápido e pouca memória.
- Fronteira em um heap com remoção preguiçosa: em vez de alterar uma entrada,
  insere-se outra melhor, e a antiga é ignorada ao sair.
- Heurística atualizada a cada movimento, sem reler o tabuleiro inteiro.

**Sem solução.** Metade das permutações é impossível. O programa detecta isso
antes de buscar, comparando a paridade da permutação com a da distância do vazio.

## Limites

O A\* guarda todos os estados que encontra, então 4×4 muito embaralhados podem
atingir o limite de memória (`--max-states`). A busca gulosa com conflito linear
vai mais longe, mas tabuleiros aleatórios de 8×8 já passaram do limite nos testes.
Na web, cada busca para em 40 mil estados.

## Estrutura

```
npuzzle/
  engine/              o algoritmo, sem terminal nem web
    board.py           tabuleiro, leitura de arquivo, geração, solubilidade
    heuristics.py      as três heurísticas
    search.py          a busca
  cli.py               linha de comando
  web/
    api.py             API FastAPI
    static/            interface, sem framework nem etapa de build
      css/  js/  fonts/
tests/                 test_engine.py, test_cli.py, test_web.py
examples/              tabuleiros no formato do enunciado
```


A fonte Rubik é distribuída sob a SIL Open Font License.

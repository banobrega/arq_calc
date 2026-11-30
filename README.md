# arq-calc

Duas calculadoras para arquitetos e estudantes de arquitetura: **índices urbanísticos** e **rampa com verificação da NBR 9050**. Os resultados e um desenho técnico se atualizam enquanto você digita.

![Calculadora de índices urbanísticos: campos de áreas e limites à esquerda, quadro de áreas e índices e situação de cada índice à direita](docs/assets/tela-indices.png)

## O problema

Conferir os parâmetros de um projeto é uma conta pequena, mas repetida dezenas de vezes: a cada mudança de planta, alguém refaz taxa de ocupação, coeficiente de aproveitamento e taxa de permeabilidade na calculadora do celular, e compara com a lei da zona. No caso das rampas, a mesma coisa acontece com inclinação, comprimento e desnível. Um erro de digitação passa despercebido e só aparece na aprovação.

O arq-calc faz essas contas no navegador e compara com os limites que você informar. Os índices aparecem num quadro de áreas, como o carimbo de uma prancha, com a situação de cada um logo abaixo, tudo numa única tela de notebook. A rampa aparece desenhada em corte, em proporção real, com as linhas de limite da norma.

## Como rodar localmente

### No Windows, com o instalador

1. Baixe o projeto e descompacte a pasta `arq-calc`.
2. Dê dois cliques em `instalar.bat`. Ele procura o Python 3.11 ou mais recente (e oferece instalar pelo winget se não encontrar), cria o ambiente virtual, instala as dependências e, se você quiser, roda os testes e cria um atalho na área de trabalho.
3. Nas próximas vezes, abra o app com `iniciar.bat`. O navegador abre sozinho em http://127.0.0.1:5000.

### Em qualquer sistema, pelo terminal

Requer Python 3.11 ou mais recente.

```bash
git clone https://github.com/<seu-usuario>/arq-calc.git
cd arq-calc
python -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

Abra http://127.0.0.1:5000 no navegador.

Para rodar os testes:

```bash
pip install -r requirements-dev.txt
pytest
```

## As calculadoras

### Índices urbanísticos

Entradas, todas em m²: área do terreno, área de projeção, área construída e área permeável.

| Índice | Fórmula |
| --- | --- |
| Taxa de ocupação (%) | área de projeção ÷ área do terreno × 100 |
| Coeficiente de aproveitamento | área construída ÷ área do terreno |
| Taxa de permeabilidade (%) | área permeável ÷ área do terreno × 100 |
| Área total permeável (m²) | área permeável |

A **área de projeção** é toda a área coberta vista de cima e conta uma vez só. A **área construída** soma todos os pavimentos e pode passar da área do terreno, por isso um coeficiente maior que 1 é normal.

Cada índice aparece assim que os campos dele estiverem válidos, sem esperar os outros. Se você informar os limites da zona (taxa de ocupação máxima, coeficiente máximo e taxa de permeabilidade mínima), cada índice mostra se está dentro ou fora e quanto sobra ou falta, em pontos percentuais e em m².

### Rampa

Escolha o que descobrir e informe os outros dois valores. Comprimento (c) e altura (h) em metros, inclinação (i) em %.

| Modo | Fórmula |
| --- | --- |
| Inclinação | i = (h ÷ c) × 100 |
| Comprimento | c = (h ÷ i) × 100 |
| Altura | h = (c × i) ÷ 100 |

O resultado também mostra a inclinação como razão 1:n e em graus (arco tangente de i ÷ 100). Acima de 100 %, a razão é escrita como m:1, que é mais fácil de ler que 1:0,3.

Verificação de um segmento de rampa:

| Inclinação | Regra aplicada |
| --- | --- |
| até 5 % | Não é considerada rampa |
| acima de 5 % até 6,25 % | Desnível máximo de 1,50 m por segmento |
| acima de 6,25 % até 8,33 % | Desnível máximo de 0,80 m por segmento |
| acima de 8,33 % (1:12) | Não conforme |

A comparação usa a inclinação arredondada a duas casas, como a norma escreve os limites. Assim, uma rampa de exatamente 1:12 (8,333… %) fica conforme. Quando a rampa não é conforme, a calculadora diz o que ajustar: comprimento mínimo, inclinação menor ou quantos segmentos com patamares.

### Entrada de números

Vírgula e ponto funcionam como separador decimal: `12,5` e `12.5` valem 12,5. Com os dois juntos, o último é o decimal (`1.234,56`). Um ponto único seguido de exatamente três dígitos é lido como milhar, como se escreve no Brasil: `1.200` vale mil e duzentos. Os resultados saem sempre no formato brasileiro, como `1.234,56`.

## Aviso sobre limites legais e NBR 9050

> **Esta é uma ferramenta de apoio, não um parecer técnico.**
>
> Os limites de taxa de ocupação, coeficiente de aproveitamento e taxa de permeabilidade variam por zona e por município. Por isso a calculadora não traz nenhum valor pronto: você informa os da lei de uso e ocupação do solo que se aplica ao lote.
>
> Os limites de rampa ficam em `app/calculos/constantes.py` e **devem ser conferidos na versão vigente da ABNT NBR 9050 antes de publicar ou usar o projeto em trabalho real**. A norma é revisada periodicamente e traz condições que esta calculadora não verifica, como número máximo de segmentos, dimensões de patamares, largura, corrimãos, guias de balizamento e regras específicas para reformas.

## API

A interface não calcula nada: ela envia os campos para a API e desenha a resposta. Toda fórmula vive nos módulos Python.

```http
POST /api/indices
Content-Type: application/json

{"area_terreno": "360", "area_projecao": "180", "taxa_ocupacao_max": "60"}
```

Responde sempre 200, com o que foi possível calcular e os erros por campo, porque o cálculo é parcial por natureza.

```http
POST /api/rampa
Content-Type: application/json

{"modo": "inclinacao", "comprimento": "9,6", "altura": "0,8"}
```

Responde 200 com os três valores, a razão, os graus e a verificação, ou 422 com as mensagens por campo. Um corpo que não seja JSON recebe 400.

Exemplos completos de resposta estão na [documentação visual](docs/index.html).

## Estrutura do projeto

```
arq-calc/
├── app/
│   ├── __init__.py          fábrica da aplicação Flask
│   ├── rotas.py             páginas e endpoints JSON
│   ├── calculos/            módulos puros, sem Flask
│   │   ├── indices.py       índices urbanísticos e comparação com limites
│   │   ├── rampa.py         fórmulas de rampa e verificação NBR 9050
│   │   ├── constantes.py    limites da NBR 9050 (conferir antes de publicar)
│   │   └── numeros.py       leitura de vírgula/ponto e formatação brasileira
│   ├── templates/           base.html, indices.html, rampa.html
│   └── static/              css/estilo.css, js/comum.js, indices.js, rampa.js
├── tests/                   pytest: fórmulas, validações, limites e API
├── docs/                    documentação visual (index.html) e capturas
├── requirements.txt         Flask, versão fixada
├── requirements-dev.txt     pytest, para desenvolvimento
├── run.py
├── instalar.bat             instalador para Windows
├── iniciar.bat              abre o app no Windows depois de instalado
└── LICENSE                  MIT
```

## Documentação visual

A pasta `docs/` tem uma página estática com as capturas das duas calculadoras, o sistema visual (paleta, tipografia, hachura), a lógica do desenho da rampa, as regras e exemplos da API: [docs/index.html](docs/index.html). Ela abre direto no navegador e pode ser publicada no GitHub Pages apontando para a pasta `docs`.

Para entender cada tecnologia usada (Python, Flask, Jinja2, HTML, CSS, JavaScript, SVG, JSON, pytest, venv, Git e os `.bat`), com analogias do mundo da arquitetura, diagramas e trechos reais do código, abra o [guia das tecnologias](docs/tecnologias.html).

## Decisões de projeto

- **Prancha técnica como linguagem visual.** As páginas imitam uma folha de desenho: moldura com margem esquerda maior (a faixa de encadernação) e um carimbo com os resultados.
- **Índices numa tela só.** A calculadora de índices cabe inteira numa tela de notebook Full HD com o Windows em 125 % (cerca de 1536 × 730 px úteis no navegador), sem barra de rolagem: áreas e limites lado a lado, quadro e situação de cada índice à direita. Uma versão anterior tinha uma planta esquemática do lote, retirada para manter o foco nos números.
- **Rampa em proporção real.** Uma rampa de 8 % parece quase plana, e é isso que ela é. Exagerar a escala vertical deixaria o desenho mais vistoso e menos verdadeiro.
- **Só tema claro**, por pedido do cliente, com texto em grafite azulado (contraste de 10,6:1 sobre o fundo) no lugar do preto.
- **Uma família tipográfica**, Barlow, em duas larguras: a normal para texto e campos, a semicondensada para títulos, cotas e carimbo.
- **Acessibilidade** sem alarde: labels ligados aos campos, erros ligados por `aria-describedby`, resultados anunciados por `aria-live`, foco visível, navegação por teclado no seletor de modo e respeito a `prefers-reduced-motion`.

## Ideias de evolução

- Guardar e comparar cenários de um mesmo projeto ("antes e depois da mudança").
- Tabela de parâmetros por zona para alguns municípios, com fonte e data da lei.
- Rampa com vários segmentos e patamares, verificando também comprimento de patamar e número de segmentos.
- Planta esquemática do lote como opção, com recuos frontal, lateral e de fundos, informando as dimensões do terreno.
- Exportar a prancha como PDF ou SVG para anexar ao memorial.
- Testes de interface com Playwright.

## Commits sugeridos

O histórico do repositório segue estas etapas:

1. `Estrutura inicial do projeto`
2. `Cálculos de índices e rampa com testes`
3. `API JSON para índices e rampa`
4. `Interface com desenhos técnicos em tempo real`
5. `README e documentação visual`
6. `Instalador para Windows`
7. `Guia visual das tecnologias`

## Licença

[MIT](LICENSE).

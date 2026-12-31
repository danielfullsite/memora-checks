<h1 align="center">
  <img src="docs/brand/memora.svg" width="72" height="72" alt=""><br>
  Memora Checks
</h1>

<p align="center">
  <strong>Ferramenta de código aberto para testar regressões na recuperação de informações em sistemas RAG e na busca em documentos. Funciona localmente e na integração contínua (CI).</strong>
</p>

<p align="center">
  Seu aplicativo consulta documentos antes de a IA responder? Quando você altera o modelo de embeddings, a segmentação do texto (chunking), o modelo de reordenação (reranker) ou o índice, o Memora Checks compara as duas versões e mostra quais perguntas perderam a fonte esperada.
</p>

<p align="center">
  <a href="https://danielfullsite.github.io/memora-checks/try/#en/one"><strong>Teste uma pergunta (em inglês)</strong></a> · <a href="https://danielfullsite.github.io/memora-checks/try/#en/resume">Reabra um par salvo (em inglês)</a><br>
  Compare duas listas ordenadas de resultados no navegador usando IDs anônimos. Sem instalação ou conta.
</p>

<p align="center">
  <a href="https://github.com/danielfullsite/memora-checks/actions/workflows/ci.yml"><img alt="Status do CI" src="https://img.shields.io/github/actions/workflow/status/danielfullsite/memora-checks/ci.yml?branch=main&label=CI"></a>
  <a href="https://pypi.org/project/memora-checks/"><img alt="Versão no PyPI" src="https://img.shields.io/pypi/v/memora-checks?label=PyPI"></a>
  <a href="https://www.npmjs.com/package/memora-checks"><img alt="Versão no npm" src="https://img.shields.io/npm/v/memora-checks?label=npm"></a>
  <a href="LICENSE"><img alt="Licença: Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-blue"></a>
</p>

<p align="center">
  <a href="docs/README.md">Documentação (em inglês)</a> ·
  <a href="https://htmlpreview.github.io/?https://github.com/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/demo.html">Demonstração ao vivo</a> ·
  <a href="examples/README.md">Exemplos (em inglês)</a> ·
  <a href="lab/README.md">Benchmarks (em inglês)</a>
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.es.md">Español</a> · Português · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a>
</p>

<details>
<summary>Verifique uma mudança no seu aplicativo · piloto gratuito</summary>

Já tem resultados de duas versões? [Compare uma pergunta (em inglês)](https://danielfullsite.github.io/memora-checks/try/#en/one) com as listas de resultados que você já possui. [Veja um exemplo (em inglês)](https://danielfullsite.github.io/memora-checks/try/#en).

1. Escolha uma pergunta e uma fonte verificada. Atribua a cada documento o mesmo identificador (alias) nas duas execuções.
2. Insira as listas ordenadas e defina `k` como o número de resultados usados pelo seu aplicativo. Por exemplo, com `k = 2`, a fonte `D2` sai das duas primeiras posições quando `D2 D1 D3` passa a ser `D1 D3 D2`.
3. Confirme o método e escolha **Compare locally**. Use **Save pair with IDs** para verificar a próxima atualização. Mantenha esse arquivo privado.

Quer ajuda com duas mudanças? [Solicite um piloto gratuito (em inglês)](https://github.com/danielfullsite/memora-checks/issues/159) informando apenas seu fluxo de trabalho, a função de quem fará a revisão e uma possível semana de início. Não inclua perguntas, arquivos ou IDs.

</details>

<p align="center">
  <a href="examples/lancedb-upgrade/README.md">
    <picture>
      <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/img/terminal-dark-narrow.svg">
      <source media="(max-width: 600px)" srcset="docs/img/terminal-light-narrow.svg">
      <source media="(prefers-color-scheme: dark)" srcset="docs/img/terminal-dark.svg">
      <img src="docs/img/terminal-light.svg" width="880" alt="Saída do memora-checks no terminal para 300 perguntas. O recall@5 sobe de 0,9267 para 0,94, mas 8 perguntas perdem a fonte esperada. Para as três primeiras dessas perguntas, o terminal mostra a fonte perdida e sua posição antes e depois da atualização. O código de saída é 1.">
    </picture>
  </a>
</p>

<p align="center">
  <sub>Teste com 300 perguntas públicas após a atualização do LanceDB da versão 0.17.0 para a 0.42.1. A pontuação subiu e oito perguntas perderam a fonte.<br>Saída real com cores adicionadas, linhas longas quebradas e lista abreviada.</sub>
</p>

<p align="center">
  <a href="https://danielfullsite.github.io/memora-checks/what-the-average-hides/"><strong>Veja o que a média esconde</strong></a>: dez mudanças na busca, 3.672 perguntas públicas, cada uma comparada antes e depois.
</p>

- **Resultados por pergunta.** Cada fonte que saiu da lista de resultados ou entrou nela, com sua posição antes e depois.
- **Feito para CI e pre-commit.** Por padrão, o código de saída é 1 quando uma pergunta perde sua fonte. [Configure a verificação (em inglês)](docs/guide.md#make-the-check-part-of-your-next-release).
- **Python e Node.js.** A mesma comparação pela linha de comando de qualquer uma das linguagens ou por meio de uma biblioteca.
- **Texto, JSON, CSV ou HTML.** O relatório HTML é um único arquivo que você pode abrir e compartilhar.
- **Executado na sua máquina.** Sem dependências, sem conta e sem chave de API.

## Um comentário em cada pull request

> ### 🔴 Memora: 2 of 10 search tests got worse
> 8 still find their source.
>
> **Do you ship to Canada?**<br>
> Before: `shipping.md` came 1st<br>
> Now: nothing is found

Um comentário por pull request, atualizado a cada push, inclusive em pull requests de forks. Quando nenhuma pergunta apresenta melhora ou piora, aparece apenas a indicação verde de aprovação. ([Veja em uma loja fictícia (em inglês)](https://github.com/danielfullsite/memora-demo/pull/1))

**Pelo site do GitHub, sem instalar nada.** Para projetos em Python. Adicione estes dois arquivos e substitua `my_app.search:search` pela sua própria função de busca.

```yaml
# .github/workflows/retrieval-check.yml
name: Retrieval check
on: pull_request
permissions:
  contents: read
jobs:
  retrieval:
    runs-on: ubuntu-latest
    steps:
      - uses: danielfullsite/memora-checks@v0.1.20
        with:
          search: my_app.search:search
```

```yaml
# .github/workflows/memora-comment.yml
name: Memora comment
on:
  workflow_run:
    workflows: [Retrieval check]
    types: [completed]
permissions:
  actions: read
  pull-requests: write
jobs:
  comment:
    if: github.event.workflow_run.event == 'pull_request'
    runs-on: ubuntu-latest
    steps:
      - uses: danielfullsite/memora-checks@v0.1.20
```

A ferramenta gera perguntas em rascunho a partir dos títulos e subtítulos dos seus documentos e compara cada pull request com sua branch de destino. As perguntas em rascunho nunca bloqueiam um merge. [Opções, permissões e limites (em inglês)](docs/guides/github-action.md)

**Pelo seu computador**, se a busca exigir um cliente, uma chave ou um índice, ou se você quiser escolher as perguntas antes:

```sh
pip install memora-checks
memora-checks init
```

A ferramenta localiza sua função de busca, prepara as perguntas e cria os workflows. [Como funciona (em inglês)](docs/guides/pr-comment.md)

## Instalação

```sh
pip install memora-checks                  # Python 3.10 or later
npm install --save-dev memora-checks       # Node.js 20 or later
```

Se o `pip` retornar `externally-managed-environment`, crie primeiro um ambiente virtual: `python3 -m venv .venv && . .venv/bin/activate`.

Não pode adicionar um pacote ao seu CI? Em vez disso, [copie um único arquivo Python (em inglês)](docs/guides/copy-one-file.md) para o seu repositório.

Trabalhando com um agente de programação? O [AGENTS.md (em inglês)](AGENTS.md) descreve as etapas e o que ele deve perguntar antes de começar.

Para experimentar com um pequeno exemplo fictício antes de adicionar a ferramenta a um projeto:

```sh
uvx memora-checks --demo
npx memora-checks --demo
```

<a id="use-it-on-your-app"></a>

## Uso

**1. Registre o que sua busca retorna hoje.** Para cada pergunta, indique a fonte esperada. Passe sua função de busca para `record()`. Cinco perguntas são suficientes para começar.

```python
# record_search.py
import sys

from memora_checks import record
from my_app import search  # your search function

questions = {
    "What is the refund window?": ["returns-v2"],
    "Where do I download an invoice?": ["billing"],
}

record(sys.argv[1], questions, lambda q: [hit.id for hit in search(q)])
```

```sh
python record_search.py before.jsonl
```

**2. Altere a busca e registre os resultados novamente.**

```sh
python record_search.py after.jsonl
```

**3. Compare.** Defina `--k` como o número de resultados que seu modelo recebe.

```sh
memora-checks before.jsonl after.jsonl --k 5
```

```text
recall@5: 1.0 before, 0.5 after (2 questions)
1 worse, 0 better, 0 mixed, 0 lower
  WORSE What is the refund window?: lost returns-v2 (rank 1 -> not returned)
```

Para gerar um relatório que pode ser aberto no navegador, acrescente `--format html --output report.html`. Ele contém suas perguntas e os IDs das fontes, portanto revise-o antes de compartilhar.

<details>
<summary>As mesmas etapas em Node.js</summary>

```js
// record-search.mjs
import { record } from "memora-checks/ranked";
import { search } from "./my-app.js"; // your search function

const questions = {
  "What is the refund window?": ["returns-v2"],
  "Where do I download an invoice?": ["billing"],
};

await record(process.argv[2], questions, async (q) => (await search(q)).map((hit) => hit.id));
```

```sh
node record-search.mjs before.jsonl
# make your change
node record-search.mjs after.jsonl
npx memora-checks before.jsonl after.jsonl --k 5
```

</details>

Já possui arquivos de resultados? [Mapeie seus próprios campos JSON ou JSONL (em inglês)](python/README.md#your-own-result-file) em vez de registrar tudo novamente.

```sh
memora-checks before.json after.json --k 5 \
  --fields rows=results,id=query_id,relevant=gold,retrieved=ids
```

## Integração contínua

Inclua `before.jsonl` em um commit. A cada pull request, compare os novos resultados com os desse arquivo. O job falha quando uma pergunta perde sua fonte. Use um índice de teste que o job possa construir ou acessar.

```yaml
# .github/workflows/retrieval.yml
name: Retrieval
on: pull_request
permissions:
  contents: read
jobs:
  compare:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-python@v6
        with:
          python-version: "3.12"
      - run: pip install -r requirements.txt memora-checks
      - run: python record_search.py after.jsonl
      - run: memora-checks before.jsonl after.jsonl --k 5 --github-summary
```

| Código de saída | Significado |
| ---: | --- |
| 0 | O número de perguntas que perderam a fonte ficou dentro do limite definido por `--max-lost` |
| 1 | O número de perguntas que perderam a fonte ultrapassou o limite (zero por padrão) |
| 2 | Os arquivos não podem ser comparados |

O `memora-checks init` pode escrever as perguntas, a linha de base e o workflow para você, em [Python (em inglês)](python/README.md#set-it-up-in-your-own-repository) ou [Node.js (em inglês)](javascript/README.md#set-it-up-in-your-own-project). Para evitar manter um arquivo de linha de base, use o [workflow que executa as duas versões (em inglês)](examples/github-actions/README.md).

## Integrações

| Ferramenta | Guia |
| --- | --- |
| LangChain | [Compare dois retrievers (em inglês)](docs/guides/langchain-retriever.md) · [Registre uma chain (em inglês)](python/README.md#langchain) · [`langchain-memora-checks` (em inglês)](integrations/langchain/README.md) |
| LlamaIndex | [Verifique uma reindexação (em inglês)](examples/stale-rag/README.md) |
| pytest | [Duas fixtures (em inglês)](python/README.md#inside-pytest) |
| Bancos vetoriais | [Adaptadores (em inglês)](examples/adapters/README.md) para Qdrant, Chroma e outros |
| Ragas, Promptfoo, DeepEval | [Reutilize suas exportações (em inglês)](docs/README.md#integrations) |
| Haystack, Dify | [Pipeline Haystack (em inglês)](examples/haystack/README.md) · [Captura no Dify (em inglês)](examples/dify-capture/README.md) |

<a id="benchmark-lab"></a>

## Resultados medidos

As três mudanças abaixo aumentaram o total de acertos, mas algumas perguntas perderam a fonte esperada. Conta-se um acerto quando uma fonte esperada aparece entre os 5 ou 3 primeiros resultados, conforme o teste.

| Mudança | Perguntas | Acertos | Perdas | Ganhos |
| --- | ---: | ---: | ---: | ---: |
| [LanceDB 0.17.0 para 0.42.1 (em inglês)](reports/2026-12-two-year-upgrade/README.md), primeiros 5 | 300 | 278 para 282 | **8** | 12 |
| [Embeddings MiniLM-L6 para MPNet (em inglês)](lab/01-retrieval-depth/README.md), primeiros 3 | 3.672 | 1.682 para 1.731 | **318** | 367 |
| [Adição de um reranker cross-encoder (em inglês)](research/rank-v4/README.md), primeiros 3 | 3.672 | 1.388 para 1.579 | **214** | 405 |

A primeira linha usa perguntas do SQuAD, e as outras duas usam cinco conjuntos de dados do BEIR. Cada estudo inclui seus dados, código e limitações. [Todos os estudos (em inglês)](lab/README.md)

**Correção, 26 de dezembro de 2026:** em um dos cinco conjuntos de dados, ArguAna, a maioria das consultas recupera o próprio texto. Ao excluir das duas listas de resultados o documento que contém o próprio texto da consulta, o reranker perde **182** acertos e a mudança de embeddings perde **323**. Obrigado a John6666, que [identificou o problema (em inglês)](https://discuss.huggingface.co/t/a-reranker-left-recall-10-identical-and-214-of-1-388-queries-lost-their-evidence/194610/4). [Detalhes (em inglês)](research/rank-v4/README.md#correction-december-26-2026)

## Limitações

- A ferramenta verifica quais fontes foram recuperadas, não se a resposta gerada está correta.
- Você decide qual fonte cada pergunta deve encontrar. Um rótulo incorreto leva a um resultado incorreto.
- Os IDs das fontes devem permanecer iguais entre as execuções. Se a reconstrução do índice os modificar, mapeie-os primeiro.
- Uma amostra pequena pode não detectar uma regressão. [Veja de quantas perguntas você precisa (em inglês)](lab/02-smoke-tests/README.md).

## Como contribuir

Relatos de bugs, adaptadores e exemplos são bem-vindos. Comece pelo [guia de contribuição (em inglês)](CONTRIBUTING.md) ou por uma [issue adequada para iniciantes (em inglês)](https://github.com/danielfullsite/memora-checks/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22). Para obter ajuda, use [Discussions](https://github.com/danielfullsite/memora-checks/discussions). Relate vulnerabilidades conforme a [política de segurança (em inglês)](SECURITY.md).

Executou a ferramenta em seu próprio projeto? [Conte o que ela encontrou (em inglês)](https://github.com/danielfullsite/memora-checks/issues/new?template=tried-it.yml), inclusive quando não encontrou nada ou não funcionou. Para receber avisos sobre novas versões, escolha **Watch → Custom → Releases** no topo desta página. Cada versão consta no [changelog (em inglês)](CHANGELOG.md), e [os próximos passos (em inglês)](CONTRIBUTING.md#what-comes-next) estão no guia de contribuição.

## Licença

[Apache-2.0 (em inglês)](LICENSE). Desenvolvido pela [Memora](https://memora.services). A [implementação de referência Memora Core](https://github.com/danielfullsite/memora-core), um projeto separado, também está disponível sob a licença Apache-2.0. O Checks funciona localmente sem uma conta Memora Cloud. Os serviços hospedados e módulos privados estão fora desta distribuição.

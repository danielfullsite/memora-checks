# Memora Checks: descubra quais perguntas a sua última mudança no RAG quebrou

[English](README.md) · [简体中文](README.zh-CN.md) · [Español (skills)](skills/README.es.md)

Você trocou o modelo de embeddings, mudou o chunking ou atualizou um documento. A média parece igual, mas algumas perguntas que ontem recuperavam a fonte certa agora não recuperam mais. O Memora Checks compara as duas execuções pergunta por pergunta e nomeia as que pioraram.

```text
recall@2: 0.5 before, 0.5 after (2 questions)
1 worse, 1 better, 0 mixed, 0 lower
  WORSE refund window?: lost returns-v2 (rank 1 -> rank 3)
```

Roda local, código aberto (Apache-2.0), sem conta, sem chave de modelo, sem dependências.

## Teste em 30 segundos

```sh
pip install memora-checks && memora-checks --demo      # Python 3.10+
npx memora-checks --demo                                # ou Node.js 20+
```

Sem instalar nada: [abra a demonstração no navegador](https://htmlpreview.github.io/?https://github.com/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/demo.html) (em inglês), com 300 perguntas públicas antes e depois de atualizar o LanceDB.

Os dois comandos imprimem as três linhas acima a partir de duas perguntas inventadas. Depois, aponte a ferramenta para a sua própria exportação: veja «Primeira verificação no seu projeto» abaixo.

Se ela nomear uma pergunta que você teria colocado em produção quebrada, uma estrela neste repositório é como a próxima pessoa vai encontrá-la.

## O número: um cross-encoder manteve o Recall@10 idêntico e ainda assim moveu 1.313 primeiros acertos

![As mesmas 3.672 consultas do BEIR, quatro mudanças de recuperação: quantos primeiros acertos desceram e quantos saíram do top 3](research/rank-v4/chart.svg)

Em 3.672 consultas de cinco corpora do BEIR (SciFact, NFCorpus, ArguAna, SCIDOCS, FiQA), reordenar o mesmo top 10 do BM25 com um cross-encoder (ms-marco-MiniLM-L6-v2) mantém o Recall@10 inalterado por construção. Pergunta por pergunta, a história é outra: o primeiro acerto julgado relevante desceu em **495** consultas (subiu em 818), e **214 consultas perderam o último acerto relevante do top 3** (405 ganharam um). Um pipeline que passa só três documentos ao modelo perde a evidência nessas 214 enquanto o Recall@10 diz «sem mudança». Um reranker bi-encoder faz o mesmo (485 abaixo, 220 fora do top 3).

Reproduza offline com as classificações congeladas, só biblioteca padrão:

```sh
cd research/rank-v4 && python score.py        # imprime 24 linhas; compare com results.txt
```

[Método, protocolo e reexecução completa a partir do BEIR](research/rank-v4/README.md) · [a execução anterior com 623 consultas](research/rank-v3/README.md)

Limites que importam: um cross-encoder e um bi-encoder MiniLM, não um reranker LLM; uma única máquina arm64, então empates próximos podem diferir em outra enquanto os rankings congelados reproduzem exatamente; os rótulos do BEIR são incompletos; o corte em três é ilustrativo; nada aqui avalia a qualidade da resposta gerada. A afirmação é estreita: uma média não diz quais perguntas quebraram, e uma comparação pareada diz.

## Reproduza uma regressão em minutos (grátis, local)

Instale em um projeto ou ambiente virtual novo:

```sh
npm install --save-dev --ignore-scripts memora-checks
```

```sh
python -m pip install memora-checks
```

Salve estes três casos sintéticos como `baseline.json`:

```json
[
  {"question":"What is the return window?","expected":"returns-v2","actual":"returns-v2"},
  {"question":"How do I download an invoice?","expected":"billing-v1","actual":"billing-v1"},
  {"question":"Is there a holiday exception?","expected":null,"actual":"returns-v1"}
]
```

E a versão candidata como `candidate.json`:

```json
[
  {"question":"What is the return window?","expected":"returns-v2","actual":"returns-v1"},
  {"question":"How do I download an invoice?","expected":"billing-v1","actual":"billing-v1"},
  {"question":"Is there a holiday exception?","expected":null,"actual":null}
]
```

Na pasta com os dois arquivos:

```sh
python -m memora_checks baseline.json candidate.json --max-regressions 0 --json
```

```sh
./node_modules/.bin/memora-check baseline.json candidate.json --max-regressions 0 --json
```

Esperado: baseline 2/3, candidata 2/3, uma correção, uma regressão, código de saída 1. Troque o `actual` do primeiro caso de volta para `returns-v2` e rode de novo: 3/3, zero regressões, código 0.

## Primeira verificação no seu projeto

1. Escolha de 5 a 10 perguntas representativas do seu ambiente de desenvolvimento que você tenha permissão para testar. Para cada uma, confirme o ID estável do documento esperado (ou `null` se a resposta correta é abster-se).
2. Rode as perguntas na base de conhecimento aprovada e exporte o ID esperado e o primeiro ID retornado no formato JSON acima, como `baseline.json`. Não sobrescreva ao mudar a base.
3. Em um ambiente de teste, atualize um documento, uma política ou o índice. Rode as mesmas perguntas, com os mesmos rótulos e a mesma ordem, e exporte como `candidate.json`.
4. Rode um dos comandos acima. Código 0: limites atendidos; 1: pelo menos um limite falhou; 2: entrada inválida ou outro erro local.

Os dois arquivos ficam na sua máquina. Se um caso que antes acertava passou a falhar, investigue a candidata, corrija e rode de novo com a mesma comparação. Se um conhecimento novo muda a resposta correta de propósito, revise e versione essa mudança de rótulo separadamente, em vez de editar rótulos para a regressão sumir.

## Mais

- [SDK e CLI em Python](python/README.md) · [SDK e CLI em JavaScript](javascript/README.md)
- [Exemplos por framework: LangChain, LlamaIndex, Haystack, Promptfoo, DeepEval](examples/README.md) · [Adaptadores para Qdrant e Chroma](examples/adapters/)
- [Exemplo com GitHub Actions](examples/github-actions/) · [GitHub Action independente](https://github.com/danielfullsite/memora-action)
- [Como contribuir](CONTRIBUTING.md): há tarefas marcadas como `good first issue`
- Perguntas e resultados nas [Discussions](https://github.com/danielfullsite/memora-checks/discussions). Compartilhe só contagens agregadas, sem perguntas, documentos ou IDs privados.

Memora Checks é licenciado sob Apache-2.0. A verificação local compara apenas IDs recuperados e abstenções; não avalia a qualidade da resposta gerada.

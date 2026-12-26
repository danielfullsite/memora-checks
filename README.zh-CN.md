# Memora Checks：RAG 与文档检索的回归测试

[English](README.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [日本語](README.ja.md)

你换了 embedding 模型、改了切块方式，或者更新了一篇文档。平均分看起来没变，但有些昨天还能答对的问题，现在检索不到它该引用的来源了。Memora Checks 逐个问题对比两次运行，直接点名哪些问题变差了。

```text
recall@2: 0.5 before, 0.5 after (2 questions)
1 worse, 1 better, 0 mixed, 0 lower
  WORSE refund window?: lost returns-v2 (rank 1 -> rank 3)
```

本地运行，开源（Apache-2.0），不需要账号，不需要模型 API key，零依赖。

## 快速开始

```sh
pip install memora-checks && memora-checks --demo      # Python 3.10+
npx memora-checks --demo                                # 或 Node.js 20+
```

无需安装：[在浏览器中打开演示](https://htmlpreview.github.io/?https://github.com/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/demo.html)（英文），对比 LanceDB 升级前后的 300 个公开问题。

两条命令都会用两个虚构的问题打印出上面那三行。然后把它指向你自己的导出文件：见下面的「第一次检查自己的项目」。

## 实测结果：Recall@10 不变，1,313 个首命中位置改变

![同样的 3,672 条 BEIR 查询，四种检索改动：有多少首命中下移、有多少掉出前三](research/rank-v4/chart.svg)

在来自五个 BEIR 语料（SciFact、NFCorpus、ArguAna、SCIDOCS、FiQA）的 3,672 条查询上，用交叉编码器（ms-marco-MiniLM-L6-v2）对同一份 BM25 前十结果重排序，Recall@10 按构造必然不变。逐个问题看则不同：第一个被判相关的命中在 **495** 条查询里下移（818 条上移），**214 条查询在前三名里失去了最后一个相关命中**（405 条获得一个）。一个只把前三篇文档交给模型的流水线，会在这 214 条上丢掉证据，而 Recall@10 却说「没变化」。双编码器重排序的结果相同（485 条下移，220 条掉出前三）；图中的 dense 和 hybrid 两组会改变 recall，放在一起作对比。

**更正，2026 年 12 月 26 日**：在五个语料之一的 ArguAna 中，大多数查询会检索到自己的文本，占去前三名中的一个位置。去掉它之后，重排序在 1,500 个命中里丢失 **182** 个，新增 386 个；更换嵌入模型在 1,799 个命中里丢失 **323** 个，新增 376 个。感谢 John6666 [发现了这个问题](https://discuss.huggingface.co/t/a-reranker-left-recall-10-identical-and-214-of-1-388-queries-lost-their-evidence/194610/4)。[详情（英文）](research/rank-v4/README.md#correction-december-26-2026)

用冻结的排序结果离线复现，只需标准库：

```sh
cd research/rank-v4 && python score.py        # 打印 24 行结果；与 results.txt 对比
```

[方法、协议与从 BEIR 原始数据完整重跑](research/rank-v4/README.md) · [此前 623 条查询的运行](research/rank-v3/README.md) · [在浏览器里查看排序](https://memora.services/benchmarks/recall-at-k.html?method=rerank&corpus=scifact&k=3&q=scifact-1363#explore)

限制：只测了一个 MiniLM 交叉编码器和一个双编码器，没有测 LLM 重排序器；BEIR 的相关性标注不完整；「前三」这个截断只是示意；没有评测生成答案的质量。结论很窄：平均值无法告诉你弄坏了哪些问题，而配对检查可以。

## 在本地复现一次回归

在新的项目或虚拟环境里安装：

```sh
npm install --save-dev --ignore-scripts memora-checks
```

```sh
python -m pip install memora-checks
```

把下面三条合成用例存为 `baseline.json`：

```json
[
  {"question":"What is the return window?","expected":"returns-v2","actual":"returns-v2"},
  {"question":"How do I download an invoice?","expected":"billing-v1","actual":"billing-v1"},
  {"question":"Is there a holiday exception?","expected":null,"actual":"returns-v1"}
]
```

把候选版本存为 `candidate.json`：

```json
[
  {"question":"What is the return window?","expected":"returns-v2","actual":"returns-v1"},
  {"question":"How do I download an invoice?","expected":"billing-v1","actual":"billing-v1"},
  {"question":"Is there a holiday exception?","expected":null,"actual":null}
]
```

在包含这两个文件的目录里运行：

```sh
python -m memora_checks baseline.json candidate.json --max-regressions 0 --json
```

```sh
./node_modules/.bin/memora-check baseline.json candidate.json --max-regressions 0 --json
```

预期结果：baseline 2/3，candidate 2/3，一个修复，一个回归，退出码 1。把候选文件第一条的 `actual` 改回 `returns-v2`，再跑一次：3/3，零回归，退出码 0。

## 第一次检查自己的项目

1. 从你的开发环境里选 5 到 10 个有代表性、你有权限测试的问题。为每个问题确认稳定的预期文档 ID（如果应该拒答，填 `null`）。
2. 用当前已审核的知识库跑这些问题，按上面的 JSON 格式导出预期和实际的首个文档 ID，存为 `baseline.json`。改知识库时不要覆盖它。
3. 在测试环境里更新一篇文档、一条策略或索引。用同样的问题、同样的标签和顺序跑新版本，导出为 `candidate.json`。
4. 运行上面的任一命令。退出码 0 表示阈值通过；1 表示至少一个阈值失败；2 表示输入无效或其他本地错误。

两个文件都留在本地。如果一个原本正确的用例失败了，先排查候选版本、修复、再用同一组对比重跑。如果新知识有意改变了正确答案，请单独审核并版本化那次标签变更，不要为了让回归消失而悄悄改标签。

## 更多

- [Python SDK 与 CLI](python/README.md) · [JavaScript SDK 与 CLI](javascript/README.md)
- [框架示例：LangChain、LlamaIndex、Promptfoo、DeepEval](examples/README.md)
- [GitHub Actions 示例](examples/github-actions/) · [独立的 GitHub Action](https://github.com/danielfullsite/memora-action)
- [参与贡献](CONTRIBUTING.md)：有几个标记为 `good first issue` 的任务（Chroma 和 Qdrant 适配器、`--format csv`、Haystack 示例等）
- 问题与结果请发到 [Discussions](https://github.com/danielfullsite/memora-checks/discussions)。请只分享汇总数字，不要包含私有问题、文档或来源 ID。

Memora Checks 采用 Apache-2.0 许可。本地检查只比较检索到的 ID 和拒答，不评测生成答案的质量。

# Memora Checks：前回の RAG 変更で壊れた質問を見つける

[English](README.md) · [简体中文](README.zh-CN.md) · [Português](README.pt-BR.md) · [Español (skills)](skills/README.es.md)

埋め込みモデルを替えた、チャンク分割を変えた、文書を 1 件更新した。平均スコアは変わらないのに、昨日まで正しい根拠文書を取れていた質問の一部が、今日は取れなくなっている。Memora Checks は 2 回の実行を質問ごとに突き合わせ、悪化した質問を名指しします。

```text
recall@2: 0.5 before, 0.5 after (2 questions)
1 worse, 1 better, 0 mixed, 0 lower
  WORSE refund window?: lost returns-v2 (rank 1 -> rank 3)
```

ローカル実行、オープンソース（Apache-2.0）、アカウント不要、モデルの API キー不要、依存パッケージなし。

## 30 秒で試す

```sh
pip install memora-checks && memora-checks --demo      # Python 3.10+
npx memora-checks --demo                                # または Node.js 20+
```

インストール不要：[ブラウザでデモを開く](https://htmlpreview.github.io/?https://github.com/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/demo.html)（英語）。LanceDB の更新前後で、公開データの 300 問を比較しています。

どちらも架空の 2 問から上の 3 行を出力します。次に自分のエクスポートを渡してください：下の「自分のプロジェクトでの最初のチェック」。

本番に出す前に壊れた質問を 1 つでも名指しできたら、このリポジトリへのスターが次の人の見つけ方になります。

## 数字：クロスエンコーダは Recall@10 を一切変えず、1,313 件の最初の正解を動かした

![同じ 3,672 件の BEIR クエリ、4 種類の検索変更：最初の正解が下がった件数と上位 3 件から外れた件数](research/rank-v4/chart.svg)

BEIR の 5 コーパス（SciFact、NFCorpus、ArguAna、SCIDOCS、FiQA）から 3,672 クエリで、BM25 の同じ上位 10 件をクロスエンコーダ（ms-marco-MiniLM-L6-v2）で並べ替えると、Recall@10 は構造上まったく変わりません。質問ごとに見ると別の話になります。最初の適合文書の順位は **495** 件で下がり（818 件で上がり）、**214 件のクエリで上位 3 件に残っていた最後の適合文書が消えました**（405 件で新たに入りました）。モデルに上位 3 件しか渡さないパイプラインは、この 214 件で根拠を失いますが、Recall@10 は「変化なし」と言います。バイエンコーダのリランカーでも同じことが起きます（485 件下がり、220 件が上位 3 件から外れました）。

凍結した順位データから、標準ライブラリだけでオフライン再現できます：

```sh
cd research/rank-v4 && python score.py        # 24 行出力。results.txt と比較
```

[手法、プロトコル、BEIR 生データからの完全再実行](research/rank-v4/README.md) · [以前の 623 クエリの実行](research/rank-v3/README.md)

重要な限界：MiniLM のクロスエンコーダとバイエンコーダ各 1 つで、LLM リランカーではありません。arm64 の 1 台で実行したため、僅差の順位は他の環境で変わり得ますが、凍結した順位データの再現は厳密です。BEIR の適合ラベルは不完全です。「上位 3 件」の区切りは例示です。生成された回答の品質は評価していません。主張は狭いものです：平均はどの質問が壊れたか教えてくれず、ペア比較なら教えてくれる。

## 数分で回帰を再現する（無料、ローカル）

新しいプロジェクトか仮想環境にインストール：

```sh
npm install --save-dev --ignore-scripts memora-checks
```

```sh
python -m pip install memora-checks
```

次の合成ケース 3 件を `baseline.json` として保存：

```json
[
  {"question":"What is the return window?","expected":"returns-v2","actual":"returns-v2"},
  {"question":"How do I download an invoice?","expected":"billing-v1","actual":"billing-v1"},
  {"question":"Is there a holiday exception?","expected":null,"actual":"returns-v1"}
]
```

候補版を `candidate.json` として保存：

```json
[
  {"question":"What is the return window?","expected":"returns-v2","actual":"returns-v1"},
  {"question":"How do I download an invoice?","expected":"billing-v1","actual":"billing-v1"},
  {"question":"Is there a holiday exception?","expected":null,"actual":null}
]
```

2 つのファイルがあるディレクトリで：

```sh
python -m memora_checks baseline.json candidate.json --max-regressions 0 --json
```

```sh
./node_modules/.bin/memora-check baseline.json candidate.json --max-regressions 0 --json
```

期待結果：baseline 2/3、candidate 2/3、修正 1、回帰 1、終了コード 1。候補の 1 件目の `actual` を `returns-v2` に戻して再実行すると 3/3、回帰 0、終了コード 0。

## 自分のプロジェクトでの最初のチェック

1. 開発環境から、テストしてよい代表的な質問を 5〜10 件選びます。それぞれに安定した期待文書 ID を確認します（回答を控えるべきなら `null`）。
2. 承認済みのナレッジベースで質問を実行し、期待 ID と実際に返った先頭 ID を上の JSON 形式で `baseline.json` に書き出します。ナレッジを変えても上書きしないでください。
3. テスト環境で文書、ポリシー、またはインデックスを更新します。同じ質問を同じラベルと順序で実行し、`candidate.json` に書き出します。
4. 上のどちらかのコマンドを実行します。終了コード 0 はしきい値を満たした、1 は少なくとも 1 つ満たさなかった、2 は入力不正などのローカルエラーです。

どちらのファイルもローカルに残ります。以前は正解していたケースが失敗したら、候補を調査して修正し、同じ比較で再実行してください。新しいナレッジが正解を意図的に変える場合は、そのラベル変更を別途レビューしてバージョン管理し、回帰を消すためにラベルを書き換えないでください。

## さらに

- [Python SDK と CLI](python/README.md) · [JavaScript SDK と CLI](javascript/README.md)
- [フレームワーク別の例：LangChain、LlamaIndex、Haystack、Promptfoo、DeepEval](examples/README.md) · [Qdrant と Chroma のアダプタ](examples/adapters/)
- [GitHub Actions の例](examples/github-actions/) · [単体の GitHub Action](https://github.com/danielfullsite/memora-action)
- [コントリビュート](CONTRIBUTING.md)：`good first issue` ラベルの課題があります
- 質問と結果は [Discussions](https://github.com/danielfullsite/memora-checks/discussions) へ。共有するのは集計値のみにし、非公開の質問、文書、ID は含めないでください。

Memora Checks は Apache-2.0 ライセンスです。ローカルチェックは取得された ID と棄権だけを比較し、生成回答の品質は評価しません。

# SPDX-License-Identifier: Apache-2.0
"""Synthetic offline top-1 retrieval regression demo; no model or API key."""
import argparse
import json
from importlib.metadata import version
from memora_checks import collect, check

cases = [
    {"question": "returns", "expected": "returns:v2"},
    {"question": "billing", "expected": "billing:v1"},
    {"question": "shipping", "expected": "shipping:v1"},
]
baseline = {"returns": "returns:v2", "billing": "billing:old", "shipping": "shipping:v1"}
candidate = {"returns": "returns:v1", "billing": "billing:v1", "shipping": "shipping:v1"}
fixed = {row["question"]: row["expected"] for row in cases}

def build_langchain(lookup):
    from langchain_core.documents import Document
    from langchain_core.retrievers import BaseRetriever as LangChainRetriever

    class SyntheticLangChain(LangChainRetriever):
        lookup: dict[str, str]

        def _get_relevant_documents(self, query, *, run_manager):
            key = self.lookup.get(query)
            return [Document(page_content="Synthetic", metadata={"knowledge_id": key})] if key else []

    return langchain_callback(SyntheticLangChain(lookup=lookup))


def build_llamaindex(lookup):
    from llama_index.core import QueryBundle
    from llama_index.core.retrievers import BaseRetriever as LlamaRetriever
    from llama_index.core.schema import NodeWithScore, TextNode

    class SyntheticLlamaIndex(LlamaRetriever):
        def __init__(self, lookup):
            super().__init__()
            self.lookup = lookup

        def _retrieve(self, query_bundle: QueryBundle):
            key = self.lookup.get(query_bundle.query_str)
            return [NodeWithScore(node=TextNode(text="Synthetic", metadata={"knowledge_id": key}), score=1.0)] if key else []

    return llamaindex_callback(SyntheticLlamaIndex(lookup))


def top_id(items, metadata):
    if not items:
        return None
    key = metadata(items[0])["knowledge_id"]
    if not isinstance(key, str) or not key.strip():
        raise ValueError("Stable knowledge_id required")
    return key

def langchain_callback(retriever):
    return lambda question: top_id(retriever.invoke(question), lambda x: x.metadata)

def llamaindex_callback(retriever):
    return lambda question: top_id(retriever.retrieve(question), lambda x: x.node.metadata)

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--framework", choices=("langchain", "llamaindex", "both"),
                        default="both", help="Run just the selected framework (default: both).")
    args = parser.parse_args(argv)
    builders = {"langchain": (build_langchain, "langchain-core"),
                "llamaindex": (build_llamaindex, "llama-index-core")}
    selected = tuple(builders) if args.framework == "both" else (args.framework,)
    for name in selected:
        build, package = builders[name]
        base = collect(cases, build(baseline))
        bad = check(base, collect(cases, build(candidate)), max_regressions=0, min_accuracy=66)
        good = check(base, collect(cases, build(fixed)), max_regressions=0, min_accuracy=66)
        assert (bad.baseline_correct, bad.correct, bad.wins, bad.losses, bad.passed) == (2,2,1,1,False)
        assert (good.correct, good.losses, good.passed) == (3,0,True)
        print(name, json.dumps({"regression": bad.to_dict(), "fixed": good.to_dict()}))
        print(package, version(package))
    print("memora-checks", version("memora-checks"))


if __name__ == "__main__":
    main()

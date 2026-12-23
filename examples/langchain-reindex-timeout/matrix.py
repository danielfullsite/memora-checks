# SPDX-License-Identifier: Apache-2.0
"""Synthetic local reindex checkpoint inspired by LangChain issue #42502.
No provider, customer data, or model call. Reproduces the issue but does not fix it.
"""
from time import sleep
import asyncio
import json
import os
import socket
from unittest.mock import patch

os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGSMITH_TRACING_V2"] = "false"

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.indexing import index, aindex
from langchain_core.indexing.base import InMemoryRecordManager
from langchain_core.vectorstores import InMemoryVectorStore
from integrity import integrity

class LocalEmbeddings(Embeddings):
    def embed_documents(self, texts):
        if "interrupted revision" in texts:
            raise TimeoutError("synthetic timeout")
        return [[1.0] for _ in texts]
    def embed_query(self, text):
        return [1.0]

async def capture(interrupt, async_mode, cleanup):
    mgr = InMemoryRecordManager("synthetic")
    store = InMemoryVectorStore(LocalEmbeddings())
    async def refresh(*revs):
        docs=[Document(page_content=r,metadata={"source":"manual"}) for r in revs]
        kwargs=dict(cleanup=cleanup,source_id_key="source",key_encoder="sha256")
        return await aindex(docs,mgr,store,**kwargs) if async_mode else index(docs,mgr,store,**kwargs)
    await refresh("retired revision")
    old_ids=mgr.list_keys(group_ids=["manual"])
    assert len(old_ids)==1
    if interrupt:
        try:
            await refresh("retired revision","interrupted revision")
        except TimeoutError:
            pass
        else:
            raise AssertionError("fault did not fire")
    linked=len(mgr.list_keys(group_ids=["manual"]))
    await asyncio.sleep(.05)
    result=await refresh("current revision")
    observed=await store.asimilarity_search("current manual",k=2) if async_mode else store.similarity_search("current manual",k=2)
    ids={"retired revision":"manual-v1","current revision":"manual-v2"}
    return {"linked_before_final":linked,"deleted":result["num_deleted"],"old_present":bool(store.get_by_ids(old_ids)), "ranked":[ids[doc.page_content] for doc in observed]}

async def main():
    results=[]
    for mode in ("sync","async"):
        for cleanup in ("incremental","scoped_full"):
            healthy=await capture(False,mode=="async",cleanup)
            candidate=await capture(True,mode=="async",cleanup)
            data={"version":1,"k":2,"cases":[{"id":"current_manual","required":["manual-v2"],"forbidden":["manual-v1"],"before":healthy["ranked"],"after":healthy["ranked"]}]}
            normal=integrity(data)
            data["cases"][0]["after"]=candidate["ranked"]
            comparison=integrity(data)
            assert normal["decision"]=="PASS" and not healthy["old_present"]
            if candidate["old_present"]:
                assert "manual-v1" in candidate["ranked"] and comparison["decision"]=="BLOCK"
            else:
                assert comparison["decision"]=="PASS"
            results.append(dict(mode=mode,cleanup=cleanup,healthy=healthy,candidate=candidate,healthy_result=normal,candidate_result=comparison))
    print(json.dumps(results,indent=2))
if __name__=="__main__":
    # Fail rather than touch remote services if a dependency tries to connect.
    with patch.object(socket.socket,"connect",side_effect=AssertionError("network prohibited")), patch.object(socket.socket,"connect_ex",side_effect=AssertionError("network prohibited")):
        asyncio.run(main())


# SPDX-License-Identifier: Apache-2.0
"""memora-checks init and run, from zero, on small invented repositories."""

import importlib.util
import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from memora_checks.start import _belongs, _name, read_ids, read_sources

HERE = Path(__file__).resolve().parent
SEARCH = """
import re
from pathlib import Path
def words(text): return set(re.findall(r"[a-z]+", text.lower()))
def search(query, top_k=3):
    hits = [(len(words(query) & words(p.read_text())), p) for p in sorted(Path("docs").glob("*.md"))]
    return [{"text": p.read_text(), "source": str(p)} for n, p in sorted(hits, key=lambda h: (-h[0], h[1]))[:top_k] if n]
"""
DOCS = {
    "docs/returns.md": "# Returns\n\n## Refund window\nThirty days.\n\n## Damaged items\nSend a photo.\n",
    "docs/billing.md": "# Billing\n\n## Download an invoice\nOpen settings.\n",
    "docs/shipping.md": "# Shipping\n\n## Delivery times\nThree to five days.\n",
}


class Start(unittest.TestCase):
    def setUp(self):
        self.place = tempfile.TemporaryDirectory()
        self.addCleanup(self.place.cleanup)
        self.root = Path(self.place.name).resolve() / "app"

    def make(self, files, git=True):
        for name, text in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf8")
        if git:
            subprocess.run(["git", "init", "-q", "-b", "main", str(self.root)], check=True)

    def go(self, *args, code=0, **env):
        done = subprocess.run([sys.executable, "-m", "memora_checks", *args], cwd=self.root, capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONPATH": str(HERE), **env})
        said = done.stdout + done.stderr
        self.assertEqual(done.returncode, code, said)
        return said

    def init(self, *args, code=0, **env):
        """What a script or a coding agent does: ask first, then name the function. Nothing runs before that."""
        if (self.root / "retrieval-check/search.py").exists():
            return self.go("init", *args, code=code, **env)
        said = self.go("init", *args, code=2, **env)
        self.assertIn("Nothing has been run yet", said)
        self.assertFalse((self.root / "retrieval-check/search.py").exists())
        return self.go("init", "--search", said.split("--search ")[1].split()[0], *args, code=code, **env)

    def questions(self):
        return json.loads((self.root / "retrieval-check/questions.json").read_text(encoding="utf8"))["questions"]

    def test_from_zero_to_a_named_question(self):
        self.make({"shop/find.py": SEARCH, "main.py": "from shop.find import search\n", **DOCS})
        self.init()
        drafts = self.questions()
        self.assertTrue(all(item["draft"] for item in drafts))
        self.assertIn(["docs/returns.md"], [item["expected"] for item in drafts])
        flow = (self.root / ".github/workflows/retrieval-check.yml").read_text(encoding="utf8")
        self.assertIn("pull_request:", flow)
        self.assertIn("memora-checks run", flow)
        self.go("run")

        # A draft that loses its source is named and does not fail. Checked, it fails.
        (self.root / "docs/returns.md").write_text("Moved.\n", encoding="utf8")
        self.assertIn("WORSE Returns: Refund window: lost docs/returns.md", self.go("run"))
        path = self.root / "retrieval-check/questions.json"
        path.write_text(path.read_text(encoding="utf8").replace('"draft": true', '"draft": false'), encoding="utf8")
        self.go("run", code=1)
        self.go("run", "--max-lost", "9")
        self.go("run", "--accept")
        said = self.go("run")
        self.assertIn("0 worse", said)

    def test_never_replaces_a_file(self):
        mine = {"retrieval-check/questions.json": '{"questions": [{"question": "refund window", "expected": ["docs/returns.md"]}]}',
                ".github/workflows/retrieval-check.yml": "name: mine\n"}
        self.make({"find.py": SEARCH, **DOCS, **mine})
        self.init()
        for name, text in mine.items():
            self.assertEqual((self.root / name).read_text(encoding="utf8"), text)
        before = {path: path.read_bytes() for path in self.root.rglob("*") if path.is_file() and ".git/" not in str(path)}
        self.init()
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content, path)
        self.assertIn("already there", self.go("init", "--search", "find:search", code=2))

    def test_no_search_function(self):
        self.make({"app.py": "store = object()\ndef main():\n    r = store.as_retriever()\n", **DOCS})
        said = self.go("init", code=2)
        self.assertIn("app.py:3", said)
        self.assertIn("Nothing was written", said)
        self.assertFalse((self.root / "retrieval-check").exists())

    def test_a_class_that_needs_documents(self):
        code = SEARCH.replace("def search(query, top_k=3)", "class Index:\n  def __init__(self, folder): self.folder = folder\n  def search(self, query, top_k=3)")
        code = code.replace("\n    hits", "\n      hits").replace("\n    return [{", "\n      return [{").replace('Path("docs")', "self.folder")
        self.make({"find.py": code, "main.py": "from find import Index\nindex = Index('docs')\n", **DOCS})
        said = self.init(code=1)
        self.assertIn("needs folder", said)
        self.assertIn("main.py:2   index = Index('docs')", said)
        self.assertIn("still has ... on line", self.init(code=2))
        path = self.root / "retrieval-check/search.py"
        path.write_text(path.read_text(encoding="utf8").replace("folder=...", 'folder=ROOT / "docs"'), encoding="utf8")
        self.init()
        # Paths of this machine do not reach the files that are committed.
        self.assertNotIn(str(self.root), (self.root / "retrieval-check/baseline.jsonl").read_text(encoding="utf8"))

    def test_index_that_git_does_not_keep(self):
        self.make({"find.py": SEARCH.replace('"docs"', '"index"'), "build.py": "import shutil\nshutil.copytree('docs', 'index')\n",
                   ".gitignore": "index/\n", **DOCS})
        subprocess.run([sys.executable, "build.py"], cwd=self.root, check=True)
        self.assertIn("--build", self.init("--ask", "refund window", code=1))
        self.assertFalse((self.root / ".github").exists())
        command = [sys.executable, "build.py"]
        build = subprocess.list2cmdline(command) if os.name == "nt" else shlex.join(command)
        self.init("--build", build)
        self.assertIn(f"run: |\n          {build}", (self.root / ".github/workflows/retrieval-check.yml").read_text(encoding="utf8"))

    def test_key_becomes_a_secret_and_never_its_value(self):
        code = "import os\nKEY = os.environ['SHOP_API_KEY']\nHOME = os.environ.get('SHOP_UNSET')\n" + SEARCH
        self.make({"find.py": code, **DOCS})
        said = self.init(SHOP_API_KEY="very-secret-value")
        flow = (self.root / ".github/workflows/retrieval-check.yml").read_text(encoding="utf8")
        self.assertIn("SHOP_API_KEY: ${{ secrets.SHOP_API_KEY }}", flow)
        self.assertNotIn("SHOP_UNSET", flow)
        for path in self.root.rglob("*"):
            if path.is_file():
                self.assertNotIn(b"very-secret-value", path.read_bytes())
        self.assertNotIn("very-secret-value", said)

    def test_service_on_this_machine_gets_no_workflow(self):
        self.make({"find.py": "import os\nURL = os.environ['DATABASE_URL']\n" + SEARCH, **DOCS})
        said = self.init(code=1, DATABASE_URL="postgres://localhost/shop")
        self.assertIn("DATABASE_URL, which points at this machine", said)
        self.assertFalse((self.root / ".github").exists())

    def test_app_in_a_subfolder(self):
        self.make({"backend/shop/find.py": SEARCH, "backend/requirements.txt": "", **{f"backend/{name}": text for name, text in DOCS.items()}})
        top, self.root = self.root, self.root / "backend"
        self.init()
        flow = (top / ".github/workflows/retrieval-check.yml").read_text(encoding="utf8")
        self.assertIn('working-directory: "backend"', flow)
        self.assertIn("pip install -r requirements.txt", flow)

    def test_questions_and_sources_already_in_the_repository(self):
        gold = [{"query": "refund window", "relevant": ["docs/returns.md"]}, {"query": "download invoice", "relevant": ["docs/billing.md"]},
                {"query": "delivery times", "relevant": ["docs/shipping.md"]}]
        self.make({"find.py": SEARCH, "eval/gold.json": json.dumps(gold), **DOCS})
        self.init()
        self.assertEqual([item["expected"] for item in self.questions()], [row["relevant"] for row in gold])
        self.assertTrue(all(item["draft"] for item in self.questions()))

    @unittest.skipUnless(importlib.util.find_spec("langchain_core"), "needs langchain-core")
    def test_langchain_retriever(self):
        self.make({"rag.py": """
from pathlib import Path
from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.vectorstores import InMemoryVectorStore
def get_retriever():
    store = InMemoryVectorStore(DeterministicFakeEmbedding(size=32))
    store.add_documents([Document(page_content=p.read_text(), metadata={"source": str(p)}) for p in sorted(Path("docs").glob("*.md"))])
    return store.as_retriever()
""", **DOCS})
        self.init("--ask", "refund window")
        self.assertIn("searcher.invoke(question)", (self.root / "retrieval-check/search.py").read_text(encoding="utf8"))
        self.assertTrue(self.questions()[0]["expected"][0].startswith("docs/"))

    def test_nothing_of_theirs_runs_before_they_choose(self):
        trap = "from pathlib import Path\nPath('ran.txt').write_text('x')\n"
        self.make({"find.py": trap + SEARCH, "queue.py": trap, "json.py": trap, **DOCS})
        # As the installed command starts: without the current folder on the path, which python -m would add.
        code = f"import sys; sys.path.insert(0, {str(HERE)!r}); from memora_checks.__main__ import main; sys.exit(main(['init']))"
        done = subprocess.run([sys.executable, "-I", "-c", code], cwd=self.root, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn("--search find:search", done.stderr)
        self.assertFalse((self.root / "ran.txt").exists())
        self.assertFalse((self.root / "retrieval-check").exists())

    def test_functions_that_change_things_are_not_offered(self):
        names = ("delete_search", "update_query", "save_search", "run_query", "clear_similar", "send_question_search")
        self.make({"app.py": "".join(f"def {name}(query): return []\n" for name in names)
                   + "def query(query):\n    return db.execute(query)\n", **DOCS})
        self.assertIn("did not find", self.go("init", code=2))

    def test_web_search_is_not_the_first_choice(self):
        self.make({"tools_web.py": "def search(query): return []\n", "find.py": SEARCH, **DOCS})
        self.assertIn("--search find:search", self.go("init", code=2))

    def test_errors_do_not_print_keys(self):
        self.make({"find.py": "import os\ndef search(query):\n    raise RuntimeError('bad key ' + os.environ['SHOP_KEY'] + ' at postgres://bob:hunter22@db/x and sk-abcdefghijklmnop1234')\n", **DOCS})
        said = self.init(code=2, SHOP_KEY="zebra-zebra-42")
        for secret in ("zebra-zebra-42", "hunter22", "sk-abcdefghijklmnop1234"):
            self.assertNotIn(secret, said)

    def test_text_in_the_project_stays_text(self):
        evil = 'x"]+[__import__("pathlib").Path("ran.txt").write_text("x")]+["'
        self.assertEqual(read_sources({evil: [{"source": "a"}]}), ["a"])
        self.assertFalse(Path("ran.txt").exists())
        self.make({"find.py": SEARCH.replace('"source": str(p)', '"source": str(p) + "\\n::error::hello"').replace("    return [", "    return [", 1), **DOCS})
        self.init("--ask", "refund window")
        self.assertNotIn("\n::error::", self.go("run"))

    def test_logs_of_real_people_are_not_copied(self):
        rows = [{"query": f"private question number {n}"} for n in range(5)]
        self.make({"find.py": SEARCH, "logs/queries.json": json.dumps(rows), **DOCS})
        self.init()
        self.assertFalse(any("private" in item["question"] for item in self.questions()))

    def test_workflow_follows_the_main_branch_and_ordinary_settings_stay_out(self):
        code = "import os\nA = os.getenv('HOME')\nB = os.getenv('SHOP_MODEL')\n" + SEARCH
        self.make({"find.py": code, **DOCS})
        for args in (("add", "."), ("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"), ("checkout", "-qb", "feature")):
            subprocess.run(["git", "-C", str(self.root), *args], check=True)
        self.init("--build", "echo a: b && echo c", SHOP_MODEL="small")
        flow = (self.root / ".github/workflows/retrieval-check.yml").read_text(encoding="utf8")
        self.assertIn('branches: ["main"]', flow)
        self.assertNotIn("secrets.HOME", flow)
        self.assertIn("SHOP_MODEL", flow)
        self.assertIn("run: |\n          echo a: b && echo c", flow)

    def test_signed_links_and_odd_names(self):
        self.assertEqual(_name("https://b.s3.com/a.pdf?X-Amz-Signature=abc&X-Amz-Expires=9"), "https://b.s3.com/a.pdf")
        self.assertEqual(_name("https://shop.com/help?page=2"), "https://shop.com/help?page=2")
        self.make({"my folder/find-it.py": SEARCH, 'od"d/find.py': SEARCH, **DOCS})
        self.init()
        self.go("run")

    def test_a_workflow_that_is_theirs(self):
        self.make({"find.py": SEARCH, ".github/workflows/retrieval-check.yml": "name: mine\n", **DOCS})
        self.assertIn("does not run this check", self.init())

    def test_shapes(self):
        self.assertEqual(read_ids([({"id": 1, "metadata": {"source": "a"}}, 0.5)])[1], 'hit[0]["metadata"]["source"]')
        chroma = {"ids": [["1", "2"]], "documents": [["text", "more"]], "metadatas": [[{"source": "a"}, {"source": "b"}]]}
        self.assertEqual(read_sources(chroma), ["a", "b"])
        self.assertEqual(read_sources({"chunks": []}), [])
        self.assertIsNone(read_ids("an answer in words"))
        docs = Path("/app/docs/refunds.md")
        for source in ("docs/refunds.md", "/srv/docs/refunds.md", "refunds.md#c0002", "docs/refunds.md:12", "refunds", "Refund policy"):
            self.assertTrue(_belongs(source, docs, Path("/app"), "Refund policy"), source)
        for source in ("billing.md", "about refunds.md and more", "xrefunds.md"):
            self.assertFalse(_belongs(source, docs, Path("/app"), "Refund policy"), source)


if __name__ == "__main__":
    unittest.main()

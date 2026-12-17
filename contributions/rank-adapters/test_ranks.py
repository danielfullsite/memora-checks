import unittest
from ranks import oncall, evidence


class Tests(unittest.TestCase):
    questions = [dict(id="A01", kind="answerable", held_out=False, question="secret", sources=[])]
    text = "  A01   found at rank 6  [score 0.8]  secret\nright passage in the top 5 plus up to 2 same-document sections: 1/1 = 100%"

    def test_extra(self):
        rows = oncall(self.text, self.questions)
        self.assertEqual(rows[0]["k"], 7)
        self.assertEqual(len(rows[0]["retrieved"]), 6)
        self.assertNotIn("secret", str(rows))

    def test_missing(self):
        with self.assertRaises(ValueError):
            oncall(self.text.splitlines()[1], self.questions)

    def test_holdout(self):
        with self.assertRaises(ValueError):
            oncall(self.text, [dict(self.questions[0], held_out=True)])

    def test_miss(self):
        text = self.text.replace("found at rank 6", "MISSED (best: x)").replace("1/1", "0/1")
        self.assertEqual(oncall(text, self.questions)[0]["retrieved"], [])

    def test_quotes(self):
        sample = dict(id="a", metadata=dict(kind="multi", chunks=["one two","three"], evidence=["one","two","three"]))
        log = dict(status="success",eval=dict(metadata=dict(stage="retrieval",dataset="test",dataset_hash="1")),
                   samples=[sample,dict(id="b",metadata=dict(kind="negative"))])
        self.assertEqual([len(x["retrieved"]) for x in evidence(log, 1)], [1,1,0])
        self.assertEqual([len(x["retrieved"]) for x in evidence(log, 2)], [1,1,2])
        log["samples"].append(sample)
        with self.assertRaises(ValueError):
            evidence(log, 1)

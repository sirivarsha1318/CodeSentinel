import unittest,tempfile,os
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import app
from analyzer import analyze,review_diff
class Tests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        p=patch.dict(os.environ,{"CODESENTINEL_DB":d.name+"/test.db"});p.start();self.addCleanup(p.stop)
        self.c=TestClient(app)
    def rules(self,s): return {f["rule"] for f in analyze(s)}
    def test_exec(self): self.assertIn("PY001",self.rules("eval(user_input)"))
    def test_mutable(self): self.assertIn("PY003",self.rules("def f(x=[]): pass"))
    def test_bare(self): self.assertIn("PY002",self.rules("try: pass\nexcept: pass"))
    def test_shell(self): self.assertIn("PY004",self.rules("subprocess.run(x,shell=True)"))
    def test_secret(self): self.assertIn("PY007",self.rules("api_key='example'"))
    def test_pickle(self): self.assertIn("PY005",self.rules("pickle.loads(x)"))
    def test_tls(self): self.assertIn("PY010",self.rules("requests.get(x,verify=False)"))
    def test_wildcard(self): self.assertIn("PY009",self.rules("from math import *"))
    def test_syntax(self): self.assertIn("PY008",self.rules("def :"))
    def test_safe(self): self.assertEqual(analyze("def square(x): return x*x"),[])
    def test_diff(self):
        r=review_diff("--- a/a.py\n+++ b/a.py\n@@ -8,2 +8,2 @@\n-import os\n+eval(code)\n pass")
        self.assertEqual([(x["rule"],x["line"]) for x in r],[("PY001",8)])
    def test_diff_removed(self): self.assertEqual(review_diff("+++ b/a.py\n@@ -1 +1 @@\n-eval(x)\n+pass"),[])
    def test_review_history(self):
        r=self.c.post("/api/reviews",json={"name":"sample","source":"eval(x)"});self.assertEqual(r.status_code,201)
        h=self.c.get("/api/reviews").json();self.assertEqual(h[0]["findings"][0]["rule"],"PY001");self.assertNotIn("source",h[0])
    def test_invalid(self): self.assertEqual(self.c.post("/api/reviews",json={"name":"","source":""}).status_code,422)
    def test_home(self): self.assertEqual(self.c.get("/").status_code,200)

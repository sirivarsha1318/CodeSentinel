import unittest,os,tempfile
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import app
from local_ai import summarize
class Tests(unittest.TestCase):
    def test_disabled(self):
        with patch.dict(os.environ,{},clear=True):
            self.assertFalse(TestClient(app).get("/api/ai/status").json()["configured"])
    def test_remote_rejected(self):
        with patch.dict(os.environ,{"CODESENTINEL_MODEL_URL":"https://example.com/v1","CODESENTINEL_MODEL":"model"}):
            with self.assertRaises(ValueError): summarize([])
    def test_mock_summary(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{"CODESENTINEL_DB":d+"/test.db"}),patch("local_ai.summarize",return_value="Fix dynamic execution."):
            c=TestClient(app);r=c.post("/api/reviews",json={"name":"test","source":"eval(x)"}).json()
            self.assertEqual(c.post(f"/api/reviews/{r['id']}/summary").json()["summary"],"Fix dynamic execution.")

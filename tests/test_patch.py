import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import app
from patch_review import validate_patch
class Tests(unittest.TestCase):
    def test_improved(self): self.assertEqual(validate_patch("print(1)","x=1")["status"],"improved")
    def test_invalid(self): self.assertEqual(validate_patch("x=1","def :")["status"],"invalid_syntax")
    def test_new_issue(self): self.assertEqual(validate_patch("x=1","print(1)")["introduced"],{"PY006":1})
    def test_consent(self): self.assertEqual(TestClient(app).post("/api/patch/propose",json={"source":"x=1"}).status_code,422)
    def test_propose(self):
        with patch("local_ai.propose",return_value="x=1"):
            r=TestClient(app).post("/api/patch/propose",json={"source":"print(1)","consent":True}).json()
            self.assertEqual(r["validation"]["status"],"improved")

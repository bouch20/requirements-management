"""JSON Schema の適合性試験。CI では jsonschema をインストールして実行する。"""
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

try:
    from jsonschema import Draft202012Validator
except ModuleNotFoundError as exc:
    if exc.name != "jsonschema":
        raise
    raise unittest.SkipTest("Schema 試験には jsonschema が必要") from exc

ROOT = Path(__file__).resolve().parents[1]


class TestSchema(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        schema = json.loads((ROOT / "schemas/trace-v1.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        cls.validator = Draft202012Validator(schema)
        cls.bundle = json.loads(subprocess.check_output(
            [sys.executable, "scripts/trace.py", "export", "json"], cwd=ROOT))

    def test_input_frontmatter(self):
        spec = importlib.util.spec_from_file_location("rm_trace", ROOT / "scripts/trace.py")
        trace = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(trace)
        schema = json.loads((ROOT / "schemas/frontmatter.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        for item in self.bundle["items"]:
            meta = trace.parse(ROOT / "knowledge" / item["path"])[0]
            with self.subTest(record=item["id"]):
                validator.validate(meta)
        req = trace.parse(ROOT / "knowledge/requirements/REQ-001.md")[0]
        for invalid in (dict(req, status="stable"), dict(req, **{"x-rm-derives_from": ["SPEC-001"]}),
                        {k: v for k, v in req.items() if k != "x-rm-priority"}):
            self.assertFalse(validator.is_valid(invalid))

    def test_real_exports(self):
        self.validator.validate(self.bundle)

    def test_invalid_exports(self):
        base = self.bundle
        at = next(i for i in base["items"] if i["id"] == "AT-001")
        spec = next(i for i in base["items"] if i["id"] == "SPEC-001")

        def changed(item, **fields):
            return dict(item, fields={**item["fields"], **fields})

        spec = changed(spec, metric="latency", condition="normal", unit="ms", operator="le", threshold="100")
        self.validator.validate(dict(base, items=[spec], edges=[]))
        for invalid in (dict(at, body=[]), changed(at, given="  "), changed(at, verifies="REQ-001"),
                        changed(at, metric="x"), changed(spec, threshold=100), changed(spec, threshold="NaN"),
                        changed(spec, operator="="), dict(at, prefix="REQ"),
                        dict(at, fields={k:v for k,v in at["fields"].items() if k != "then"})):
            self.assertFalse(self.validator.is_valid(dict(base, items=[invalid], edges=[])))
        minimal = dict(schema_version=1, items=[], edges=[])
        for bad in ({"items": [], "edges": []}, dict(minimal, schema_version=2),
                    dict(minimal, edges=[dict(kind="trace", s="REQ-001", t="SPEC-001")])):
            self.assertFalse(self.validator.is_valid(bad))

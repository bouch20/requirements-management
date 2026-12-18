"""全 unittest を実行し、UT/IT と対応する自動検証証跡を保存する。"""
import datetime
import inspect
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trace as rm

ROOT = rm.PROJECT
BUNDLE = ROOT / "knowledge"
OUTPUT = ROOT / "artifacts/evidence.json"


class Result(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.passed = set()

    def addSuccess(self, test):
        self.passed.add(test)
        super().addSuccess(test)


def cases(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from cases(test)
        else:
            yield test


def outcomes(planned, result):
    # subTest の失敗・スキップは外側のテストメソッドに戻す。
    failed = {getattr(t, "test_case", t) for t, _ in result.errors + result.failures}
    failed.update(result.unexpectedSuccesses)
    skipped = {getattr(t, "test_case", t) for t, _ in result.skipped + result.expectedFailures}
    # setUpClass/tearDownModule など、失敗したメソッドを特定できない場合は合格を保留する。
    fixture_error = bool(failed.difference(planned))
    rows = []
    for test in planned:
        cls = type(test)
        path = Path(inspect.getfile(cls)).resolve()
        state = "未実施"
        if test in failed:
            state = "不合格"
        elif not fixture_error and test in result.passed and test not in skipped:
            state = "合格"
        rows.append({"id": test.id(), "path": path.relative_to(ROOT).as_posix() if ROOT in path.parents else None,
                     "class": cls.__name__, "result": state})
    return rows


def records(items, tests):
    checks = rm.audit(items)["checks"]
    records = {}
    for key, check in checks.items():
        m = items[key]
        if m["_prefix"] not in ("UT", "IT"):
            continue
        path = rm.get(m, "path")
        symbols = rm.link_values(m, "symbols")
        selected = [t for t in tests if path and t["path"] == os.path.normpath(path) and t["class"] in symbols]
        missing = sorted(set(symbols) - {t["class"] for t in selected})
        states = {t["result"] for t in selected}
        if "不合格" in states:
            verdict = "不合格"
        elif not missing and states == {"合格"}:
            verdict = "合格"
        else:
            verdict = "未実施"
        records[key] = {"hash": check["hash"], "versions": check["versions"], "result": verdict,
                        "missing": missing, "tests": [t["id"] for t in selected]}
    return records


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def save(data):
    rm._write_atomic(OUTPUT, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def main():
    os.chdir(ROOT)
    OUTPUT.parent.mkdir(exist_ok=True)
    # 実行中断時に直前の合格を今回の結果として扱わない。
    run = {"version": 1, "started": now(), "complete": False}
    save(run)
    before = rm.evidence_source(ROOT)
    errors = rm.collect_errors(BUNDLE)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 2
    items = rm.load(BUNDLE)[0]
    suite = unittest.TestLoader().discover(str(ROOT / "tests"))
    planned = list(cases(suite))
    if not planned or len({t.id() for t in planned}) != len(planned):
        raise ValueError("テストが0件またはテストIDが重複しています")
    result = unittest.TextTestRunner(resultclass=Result, verbosity=1).run(suite)
    tests = outcomes(planned, result)
    linked = records(items, tests)
    if before != rm.evidence_source(ROOT):
        raise ValueError("実行中にコミットまたは作業ツリーが変化しました。再実行してください")
    if not result.wasSuccessful():
        verdict = "不合格"
    elif (result.testsRun != len(planned) or any(t["result"] != "合格" for t in tests)
          or any(row["missing"] for row in linked.values())):
        verdict = "未完了"
    else:
        verdict = "合格"
    run.update(complete=True, source=before, finished=now(), python=sys.version.split()[0],
               suite=verdict, tests=tests, records=linked, executed=result.testsRun,
               errors=[t.id() for t, _ in result.errors + result.failures])
    run["digest"] = rm.evidence_digest(run)
    save(run)
    print(f"全体 {verdict}（実行 {result.testsRun} 件） · {OUTPUT.relative_to(ROOT)}")
    for key, row in linked.items():
        print(key, row["result"], len(row["tests"]), "件")
    return 0 if verdict == "合格" else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(2)

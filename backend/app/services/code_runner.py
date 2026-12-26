"""Runs student Python against hidden tests in a separate process with a timeout.

Security note: this is a subprocess sandbox, not a full jail. It is fine for a student
project, but before opening it to the public, run each submission in a Docker container
or a service such as Judge0. CODE_EXECUTION_ENABLED=false turns it off.
"""
import json
import os
import subprocess
import sys
import tempfile

from app import config

TIME_LIMIT_SEC = 3
MAX_CODE_CHARS = 20000


def run_tests(code: str, function_name: str, tests: list[dict]) -> dict | None:
    if not config.CODE_EXECUTION_ENABLED:
        return None
    if len(code) > MAX_CODE_CHARS:
        return {"passed": 0, "total": len(tests), "error": "Code is too long", "results": []}

    cases = json.dumps(tests)
    harness = (
        "\n\nimport json as _json\n"
        "_cases = _json.loads(" + repr(cases) + ")\n"
        "_out = []\n"
        "for _c in _cases:\n"
        "    try:\n"
        "        _got = " + function_name + "(*_c['args'])\n"
        "        _out.append(_got == _c['expected'])\n"
        "    except Exception:\n"
        "        _out.append(False)\n"
        "print('__RESULT__' + _json.dumps(_out))\n"
    )

    with tempfile.TemporaryDirectory() as workdir:
        path = os.path.join(workdir, "solution.py")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(code + harness)
        try:
            proc = subprocess.run(
                [sys.executable, "-I", path],
                capture_output=True, text=True, timeout=TIME_LIMIT_SEC, cwd=workdir,
            )
        except subprocess.TimeoutExpired:
            return {"passed": 0, "total": len(tests), "error": f"Time limit exceeded ({TIME_LIMIT_SEC}s)", "results": []}

    marker = [line for line in proc.stdout.splitlines() if line.startswith("__RESULT__")]
    if not marker:
        last_err = (proc.stderr.strip().splitlines() or ["Runtime error"])[-1]
        return {"passed": 0, "total": len(tests), "error": last_err[:300], "results": []}

    results = json.loads(marker[0][len("__RESULT__"):])
    return {"passed": sum(results), "total": len(results), "error": None, "results": results}

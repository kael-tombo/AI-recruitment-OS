"""Code execution for coding assessments.

SECURITY: this class runs untrusted candidate code in a subprocess on the API
host. That is NOT an isolation boundary. It is therefore disabled by default
and refuses to run unless the operator explicitly enables it for a local,
trusted development environment (``CODE_EXECUTION_ENABLED=true``). Production
execution must use an independent, hardened runner; see
``docs/engineering/RUNNER_SECURITY.md``.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from typing import Any

UNAVAILABLE_REASON = (
    "Code execution is disabled. A verified isolated runner is required; "
    "candidate code is never executed on the API host."
)


def resolve_execution_enabled(explicit: bool | None = None) -> bool:
    """Return True only when execution is explicitly allowed and not production."""
    if explicit is False:
        return False
    try:
        from shared.core.config import get_settings

        settings = get_settings()
    except Exception:
        return False
    if getattr(settings, "is_production", False):
        return False
    if explicit is True:
        return True
    return bool(getattr(settings, "CODE_EXECUTION_ENABLED", False))


class CodeSandbox:
    """Execute code in a subprocess. Disabled unless explicitly enabled."""

    SUPPORTED_LANGUAGES: dict[str, dict[str, Any]] = {
        "python": {
            "extension": ".py",
            # sys.executable works on all platforms, including Windows where
            # `python3` may not exist.
            "command": [sys.executable or "python3"],
            "timeout": 10,
        },
        "javascript": {
            "extension": ".js",
            "command": ["node"],
            "timeout": 10,
        },
    }

    def __init__(self, enabled: bool | None = None) -> None:
        self.enabled = resolve_execution_enabled(enabled)

    def execute(
        self,
        code: str,
        language: str,
        test_cases: list[dict[str, Any]],
        timeout: int = 10,
    ) -> dict[str, Any]:
        if not self.enabled:
            return {
                "status": "unavailable",
                "error": UNAVAILABLE_REASON,
                "reason": "code_execution_disabled",
                "test_results": [],
                # No test ran, so no test count is reported.
                "total_tests": 0,
                "passed_tests": 0,
            }

        if language not in self.SUPPORTED_LANGUAGES:
            return {
                "status": "error",
                "error": f"Language '{language}' not supported",
                "test_results": [],
            }

        lang_config = self.SUPPORTED_LANGUAGES[language]
        test_results: list[dict[str, Any]] = []
        all_passed = True

        for i, test_case in enumerate(test_cases):
            input_data = test_case.get("input", "")
            expected_output = test_case.get("expected", "")

            full_code = self._prepare_test_code(code, input_data, language)
            result = self._run_code(full_code, lang_config, timeout)

            passed = (
                result["status"] == "success"
                and result["output"].strip() == str(expected_output).strip()
            )

            test_results.append({
                "test_case": i + 1,
                "input": input_data,
                "expected": expected_output,
                "actual": result["output"].strip() if result["status"] == "success" else result.get("error", ""),
                "passed": passed,
                "execution_time_ms": result.get("execution_time_ms", 0),
            })

            if not passed:
                all_passed = False

        return {
            "status": "passed" if all_passed else "failed",
            "test_results": test_results,
            "total_tests": len(test_cases),
            "passed_tests": sum(1 for t in test_results if t["passed"]),
        }

    def _prepare_test_code(self, code: str, input_data: str, language: str) -> str:
        if language == "python":
            return f"""
import sys
from io import StringIO

# Candidate code
{code}

# Test input
sys.stdin = StringIO('''{input_data}''')
"""
        elif language == "javascript":
            return f"""
// Candidate code
{code}

// Test input
process.stdin = require('stream').Readable.from(`{input_data}`);
"""
        return code

    def _run_code(self, code: str, lang_config: dict[str, Any], timeout: int) -> dict[str, Any]:
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=lang_config["extension"],
            delete=False,
        ) as f:
            f.write(code)
            f.flush()
            temp_file = f.name

        try:
            start_time = time.time()

            result = subprocess.run(
                lang_config["command"] + [temp_file],
                capture_output=True,
                text=True,
                timeout=timeout,
            )

            execution_time_ms = int((time.time() - start_time) * 1000)

            if result.returncode == 0:
                return {
                    "status": "success",
                    "output": result.stdout,
                    "execution_time_ms": execution_time_ms,
                }
            else:
                return {
                    "status": "error",
                    "error": result.stderr,
                    "execution_time_ms": execution_time_ms,
                }

        except subprocess.TimeoutExpired:
            return {
                "status": "error",
                "error": f"Execution timeout ({timeout}s)",
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
            }
        finally:
            if os.path.exists(temp_file):
                os.unlink(temp_file)

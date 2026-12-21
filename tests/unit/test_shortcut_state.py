import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DRIVER = ROOT / "tests" / "helpers" / "shortcut_state_driver.js"
GJS = Path("/usr/bin/gjs")


def javascript_runner():
    if GJS.exists():
        return [str(GJS), "-m"]
    node = shutil.which("node")
    if node is not None:
        return [node]
    return None


RUNNER = javascript_runner()


@unittest.skipIf(RUNNER is None, "GJS or Node is required to execute the shortcut state machine")
class ShortcutStateMachineTests(unittest.TestCase):
    def test_settle_gate_and_accelerator_normalization_cases_pass(self):
        completed = subprocess.run(
            [*RUNNER, str(DRIVER)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(0, completed.returncode, completed.stderr)
        lines = completed.stdout.strip().splitlines()
        self.assertEqual("passed 21", lines[-1])
        for case in (
            "conflict returning cancels the wait",
            "flapping conflict counts the delay from the last release",
            "toggling the preference does not skip the wait",
            "conflict flapping while the preference is off is still tracked",
            "conflict arising and ending entirely while off is waited for",
            "unrelated settings changes do not postpone registration",
            "unrelated settings change never shortens the wait",
            "refused registration is shown unavailable and retried on the next change",
            "destroy cancels waits and removes the binding",
            "at most one pending wait under any sequence",
            "conflict flicker inside one coalesced notification is not missed",
            "registered binding is re-added after a conflict flicker",
            "startup waits a full delay before the first registration",
            "extension re-enabled during a wait does not register early",
            "accelerator normalization",
        ):
            with self.subTest(case=case):
                self.assertIn(f"ok {case}", lines)


if __name__ == "__main__":
    unittest.main()

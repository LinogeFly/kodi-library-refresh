import subprocess
import sys
import unittest

UNSHARE = ["unshare", "--user", "--map-root-user", "--mount"]


def _canMount():
    try:
        return subprocess.call(UNSHARE + ["true"], stderr=subprocess.DEVNULL) == 0
    except OSError:
        return False


class Watcher_Remount_TestCase(unittest.TestCase):
    @unittest.skipUnless(sys.platform.startswith("linux") and _canMount(), "needs Linux user and mount namespaces")
    def test_remountCases(self):
        result = subprocess.run(
            UNSHARE + [sys.executable, "-m", "unittest", "-v", "tests.test_watcher.remount_cases"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            timeout=300,
        )
        self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()

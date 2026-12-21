import unittest

from scripts.check_public_tree import findings


class PublicTreeTests(unittest.TestCase):
    def test_sensitive_paths_do_not_depend_on_contents(self):
        for path in ["data/chat.db", "config/model.json", "memory/story.md.bak-01", ".env.local"]:
            with self.subTest(path=path):
                self.assertIn("private file", list(findings(path, b"")))

    def test_reports_location_without_value(self):
        sample = b"sk-" + b"x" * 32
        result = list(findings("example.py", b"# example\nkey = " + sample))
        self.assertEqual(result, ["line 2, service credential"])
        self.assertNotIn(sample.decode(), str(result))

    def test_non_sensitive_uses(self):
        for path in ["frontend/package-lock.json", "memory/wan.md", "tests/test_tasks.py"]:
            self.assertEqual(list(findings(path, b"def test_task_scheduled_once(): pass")), [])

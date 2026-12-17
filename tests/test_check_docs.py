import tempfile
import unittest
from pathlib import Path

from tools.check_docs import check_file


class DocumentationCheckerTests(unittest.TestCase):
    def test_valid_local_link_and_anchor(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "guide.md"
            target.write_text("# Deployment Guide\n\nContent.\n", encoding="utf-8")
            source = root / "README.md"
            source.write_text("[Guide](guide.md#deployment-guide)\n", encoding="utf-8")

            self.assertEqual(check_file(source, root), [])

    def test_missing_local_target_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "README.md"
            source.write_text("[Missing](docs/missing.md)\n", encoding="utf-8")

            findings = check_file(source, root)

            self.assertEqual(len(findings), 1)
            self.assertIn("does not exist", findings[0].message)

    def test_unclosed_fence_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "README.md"
            source.write_text("```python\nprint('unfinished')\n", encoding="utf-8")

            findings = check_file(source, root)

            self.assertEqual(len(findings), 1)
            self.assertIn("unclosed", findings[0].message)

    def test_external_links_are_not_checked_by_default(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "README.md"
            source.write_text("[GitHub](https://github.com/)\n", encoding="utf-8")

            self.assertEqual(check_file(source, root), [])


if __name__ == "__main__":
    unittest.main()

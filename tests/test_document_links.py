import unittest
from pathlib import Path


class DocumentLinksTest(unittest.TestCase):
    def test_workspace_document_paths_open_through_backend(self) -> None:
        root = Path(__file__).resolve().parents[1]
        api = (root / "app" / "main.py").read_text(encoding="utf-8")
        dashboard_js = (Path(__file__).resolve().parents[1] / "app" / "static" / "dashboard.js").read_text(
            encoding="utf-8"
        )

        self.assertIn('/workspace/{workspace_path:path}', api)
        self.assertIn('trimmed.startsWith("/workspace/")', dashboard_js)
        self.assertIn("return trimmed;", dashboard_js)


if __name__ == "__main__":
    unittest.main()

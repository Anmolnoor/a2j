import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ProjectScaffoldTest(unittest.TestCase):
    def test_chrome_extension_and_docker_scaffold_exist(self) -> None:
        manifest_path = ROOT / "extension" / "manifest.json"
        compose_path = ROOT / "docker-compose.yml"
        api_path = ROOT / "app" / "main.py"

        self.assertTrue(manifest_path.exists())
        self.assertTrue(compose_path.exists())
        self.assertTrue(api_path.exists())

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["manifest_version"], 3)
        self.assertIn("http://127.0.0.1:8000/*", manifest["host_permissions"])
        self.assertNotIn("content_scripts", manifest)
        self.assertIn("scripting", manifest["permissions"])
        self.assertIn("activeTab", manifest["permissions"])
        self.assertIn("storage", manifest["permissions"])
        self.assertIn("tabs", manifest["permissions"])
        self.assertIn("http://*/*", manifest["host_permissions"])
        self.assertIn("https://*/*", manifest["host_permissions"])

        popup_source = (ROOT / "extension" / "popup.js").read_text(encoding="utf-8")
        content_source = (ROOT / "extension" / "content.js").read_text(encoding="utf-8")
        self.assertIn("ensureContentScript", popup_source)
        self.assertIn("chrome.scripting.executeScript", popup_source)
        self.assertIn("window.__jobAssistantLoaded", content_source)

        compose = compose_path.read_text(encoding="utf-8")
        self.assertIn("job-assistant-service", compose)
        self.assertIn("/workspace", compose)
        self.assertIn("TZ: ${TZ:-America/Vancouver}", compose)

        api = api_path.read_text(encoding="utf-8")
        self.assertIn("/api/master-resume/status", api)

        popup = (ROOT / "extension" / "popup.html").read_text(encoding="utf-8")
        popup_js = (ROOT / "extension" / "popup.js").read_text(encoding="utf-8")
        self.assertIn("Add This Job to Wishlist", popup)
        self.assertIn("addJobToWishlist", popup)
        self.assertNotIn("generateDocs", popup)
        self.assertNotIn("exportPdf", popup)
        self.assertIn("/api/application-workflows/wishlist", popup_js)
        self.assertIn("Added to wishlist", popup_js)
        self.assertNotIn("Ready to apply", popup_js)
        self.assertIn("Capture wishlist in browser", popup)
        self.assertIn("captureWishlist", popup)
        self.assertIn("/api/application-workflows/wishlist-pending", popup_js)
        self.assertIn("chrome.tabs.create", popup_js)
        self.assertIn("record_id", popup_js)

    def test_popup_inserts_generated_answers_after_approval(self) -> None:
        popup = (ROOT / "extension" / "popup.html").read_text(encoding="utf-8")
        popup_js = (ROOT / "extension" / "popup.js").read_text(encoding="utf-8")
        content_js = (ROOT / "extension" / "content.js").read_text(encoding="utf-8")

        self.assertIn("loadAnswers", popup)
        self.assertIn("answersList", popup)
        self.assertIn("/artifacts", popup_js)
        self.assertIn('type: "insert-answer"', popup_js)
        self.assertIn("chrome.storage.local.set", popup_js)
        self.assertIn('message.type === "insert-answer"', content_js)

    def test_non_docker_dev_setup_is_documented(self) -> None:
        goals = (ROOT / "PROJECT_GOALS.md").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")

        self.assertIn("## V2", goals)
        self.assertIn("## Local Development (no Docker)", readme)
        self.assertIn("python3 -m venv .venv", readme)


if __name__ == "__main__":
    unittest.main()

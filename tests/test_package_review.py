import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class PackageReviewScaffoldTest(unittest.TestCase):
    def test_job_details_shows_match_report_and_previews(self) -> None:
        html = (ROOT / "app" / "static" / "index.html").read_text(encoding="utf-8")
        js = (ROOT / "app" / "static" / "dashboard.js").read_text(encoding="utf-8")
        css = (ROOT / "app" / "static" / "dashboard.css").read_text(encoding="utf-8")

        self.assertIn('id="packagePanel"', html)
        self.assertIn('id="matchSummary"', html)
        self.assertIn('id="resumePreview"', html)
        self.assertIn('id="coverLetterPreview"', html)
        self.assertIn('id="answersPreview"', html)

        self.assertIn("/artifacts", js)
        self.assertIn("match_percentage", js)
        self.assertIn("unsupported_keywords", js)

        self.assertIn(".package-panel", css)
        self.assertIn(".keyword-row", css)


if __name__ == "__main__":
    unittest.main()

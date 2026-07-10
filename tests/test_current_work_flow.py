import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class CurrentWorkFlowTest(unittest.TestCase):
    def test_current_work_panel_shows_next_step_and_actions(self) -> None:
        html = (ROOT / "app" / "static" / "index.html").read_text(encoding="utf-8")
        js = (ROOT / "app" / "static" / "dashboard.js").read_text(encoding="utf-8")

        self.assertIn('id="currentWorkNext"', html)
        self.assertIn('id="currentWorkActions"', html)

        self.assertIn("function nextStepFor", js)
        # every status has an explicit next step
        for status in ["wishlist", "ready_to_apply", "applied", "interviewing", "offer"]:
            self.assertIn(f'case "{status}"', js)
        self.assertIn("Mark Applied", js)
        self.assertIn("Follow up in 7 days", js)
        self.assertIn("Review Package", js)
        # quick actions persist through the tracker API
        self.assertIn('status: "applied"', js)
        self.assertIn("nextFollowUpDate", js)


if __name__ == "__main__":
    unittest.main()

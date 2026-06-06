import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class DashboardScaffoldTest(unittest.TestCase):
    def test_dashboard_assets_and_tracker_routes_are_wired(self) -> None:
        dashboard_html = ROOT / "app" / "static" / "index.html"
        dashboard_css = ROOT / "app" / "static" / "dashboard.css"
        dashboard_js = ROOT / "app" / "static" / "dashboard.js"
        api_path = ROOT / "app" / "main.py"

        self.assertTrue(dashboard_html.exists())
        self.assertTrue(dashboard_css.exists())
        self.assertTrue(dashboard_js.exists())

        html = dashboard_html.read_text(encoding="utf-8")
        css = dashboard_css.read_text(encoding="utf-8")
        js = dashboard_js.read_text(encoding="utf-8")
        api = api_path.read_text(encoding="utf-8")

        self.assertIn("Application Dashboard", html)
        self.assertIn("Test AI", html)
        self.assertIn("Prepare Wishlist", html)
        self.assertIn("processWishlistButton", html)
        self.assertIn("Clear Workspace", html)
        self.assertIn("clearWorkspaceButton", html)
        self.assertIn("Ready to Apply", html)
        self.assertIn("currentWorkPanel", html)
        self.assertIn("Current Work", html)
        self.assertIn("sidebar", html)
        self.assertIn("navCurrentJobName", html)
        self.assertIn('data-page-target="overview"', html)
        self.assertIn('data-page-target="applications"', html)
        self.assertIn('data-page-target="details"', html)
        self.assertIn('data-page-panel="overview"', html)
        self.assertIn('data-page-panel="applications"', html)
        self.assertIn('data-page-panel="details"', html)
        self.assertIn("currentWorkLoader", html)
        self.assertIn("current-work-loading", html)
        self.assertIn("applicationForm", html)
        self.assertIn("detailPanel", html)
        self.assertIn('id="clearFiltersButton" class="filter-clear-button"', html)
        self.assertNotIn('id="companyInput" name="company" required', html)
        self.assertNotIn('id="roleInput" name="role" required', html)
        self.assertIn("testAiButton", html)
        self.assertIn("/static/dashboard.js?v=", html)
        self.assertIn("/api/doctor/ai", js)
        self.assertIn("/api/workspace", js)
        self.assertIn("clearWorkspace", js)
        self.assertIn("processWishlistButton", js)
        self.assertIn("loadApplications({ processWishlist: false }).catch", js)
        self.assertIn("/api/application-workflows/process-wishlist", js)
        self.assertIn("/api/tracker/applications", js)
        self.assertIn("ready_to_apply", js)
        self.assertIn("renderCurrentWork", js)
        self.assertIn("workingApplication", js)
        self.assertIn("setWorkingApplication", js)
        self.assertIn("renderCurrentWork(workingApplication)", js)
        self.assertNotIn("renderCurrentWork(application);", js)
        self.assertNotIn("applications.find((item) => item.id === selectedId) || applications[0]", js)
        self.assertIn("navCurrentJobName", js)
        self.assertIn("showPage", js)
        self.assertIn("setCurrentWorkLoading", js)
        self.assertIn("activityLog", js)
        self.assertIn("copyDocumentPath", js)
        self.assertEqual(api.count('@api.post("/api/application-workflows/process-wishlist")'), 1)
        self.assertIn("dashboard-layout", css)
        self.assertIn("side-nav", css)
        self.assertIn(".page", css)
        self.assertIn(".filter-clear-button", css)
        self.assertIn("align-self: end", css)
        self.assertIn("current-work", css)
        self.assertIn("loader-dot", css)
        self.assertIn("@keyframes pulse", css)
        self.assertIn("align-content: start", css)
        self.assertIn("/api/tracker/applications", api)
        self.assertIn("/api/workspace", api)
        self.assertIn("/api/application-workflows/wishlist", api)
        self.assertIn("/api/application-workflows/process-wishlist", api)
        self.assertIn("/api/doctor/ai", api)
        self.assertIn("FileResponse", api)


if __name__ == "__main__":
    unittest.main()

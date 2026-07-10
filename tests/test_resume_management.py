import tempfile
import unittest
from datetime import date
from pathlib import Path

from app.service import JobApplicationService


class ResumeManagementTest(unittest.TestCase):
    def test_delete_resume_removes_files_and_reassigns_default(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = JobApplicationService(workspace, today=date(2026, 7, 10))
            service.import_master_resume("frontend.txt", b"Anmol Noor\nReact and TypeScript frontend developer.")
            service.import_master_resume("backend.txt", b"Anmol Noor\nPython FastAPI backend developer.")

            status = service.delete_master_resume("frontend")

            self.assertEqual([item["id"] for item in status["resumes"]], ["backend"])
            self.assertEqual(status["default_resume_id"], "backend")
            self.assertFalse((workspace / "master" / "resumes" / "frontend").exists())

    def test_delete_unknown_resume_raises(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = JobApplicationService(Path(directory), today=date(2026, 7, 10))
            with self.assertRaises(KeyError):
                service.delete_master_resume("missing")

    def test_set_default_resume_wins_selection_ties(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = JobApplicationService(workspace, today=date(2026, 7, 10))
            content = b"Anmol Noor\nPython FastAPI developer with Docker experience."
            service.import_master_resume("resume-a.txt", content)
            service.import_master_resume("resume-b.txt", content)

            status = service.set_default_resume("resume-b")
            self.assertEqual(status["default_resume_id"], "resume-b")

            application = service.capture_job_page(
                {
                    "url": "https://example.com/jobs/python",
                    "company": "Acme",
                    "role": "Python Developer",
                    "description": "Python FastAPI services with Docker.",
                }
            )
            page = (application.path / "job-page.json").read_text(encoding="utf-8")
            self.assertIn('"selected_resume_id": "resume-b"', page)

    def test_set_default_unknown_resume_raises(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = JobApplicationService(Path(directory), today=date(2026, 7, 10))
            with self.assertRaises(KeyError):
                service.set_default_resume("missing")

    def test_dashboard_has_resumes_page_wiring(self) -> None:
        root = Path(__file__).resolve().parents[1]
        html = (root / "app" / "static" / "index.html").read_text(encoding="utf-8")
        js = (root / "app" / "static" / "dashboard.js").read_text(encoding="utf-8")
        api = (root / "app" / "main.py").read_text(encoding="utf-8")

        self.assertIn('data-page-target="resumes"', html)
        self.assertIn('data-page-panel="resumes"', html)
        self.assertIn("resumeImportInput", html)
        self.assertIn("/api/master-resume/status", js)
        self.assertIn("/api/master-resume/import", js)
        self.assertIn("/api/master-resume/default", js)
        self.assertIn("data-resume-delete", js)
        self.assertIn('"/api/master-resume/{resume_id}"', api)
        self.assertIn('"/api/master-resume/default"', api)


if __name__ == "__main__":
    unittest.main()

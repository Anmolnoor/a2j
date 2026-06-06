import tempfile
import unittest
from datetime import date
from pathlib import Path

from app.service import JobApplicationService


class WorkspaceFlowTest(unittest.TestCase):
    def test_workspace_flow_creates_master_and_application_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = JobApplicationService(workspace, today=date(2026, 6, 4))

            master = service.import_master_resume(
                filename="resume.pdf",
                content=b"Anmol Noor\nPython developer\nBuilt browser automation tools.",
            )

            self.assertEqual(master.original_path, workspace / "master" / "resumes" / "resume" / "resume.original.pdf")
            self.assertEqual(master.parsed_path, workspace / "master" / "resumes" / "resume" / "resume.parsed.json")
            self.assertTrue((workspace / "master" / "resume.original.pdf").exists())
            self.assertEqual(master.profile["name"], "Anmol Noor")

            application = service.capture_job_page(
                {
                    "url": "https://example.com/jobs/python-developer",
                    "company": "Acme Inc",
                    "role": "Python Developer",
                    "description": "Build browser extensions and Python services.",
                    "fields": [
                        {
                            "selector": "#why-us",
                            "label": "Why do you want to work here?",
                            "type": "textarea",
                        }
                    ],
                    "questions": ["Why do you want to work here?"],
                }
            )

            self.assertEqual(application.id, "acme-inc/2026-06-04-python-developer")
            self.assertEqual(
                application.path,
                workspace / "companies" / "acme-inc" / "2026-06-04-python-developer",
            )
            self.assertTrue((application.path / "job-page.json").exists())

            generated = service.generate_application(application.id, template="ats-basic")

            self.assertTrue(generated.resume_docx.exists())
            self.assertTrue(generated.cover_letter_docx.exists())
            self.assertTrue(generated.answers_path.exists())
            self.assertIn("why-us", generated.answers_path.read_text())

            exported = service.export_pdf(application.id)

            self.assertTrue(exported.resume_pdf.exists())
            self.assertTrue(exported.cover_letter_pdf.exists())
            self.assertIn(b"Anmol Noor", exported.resume_pdf.read_bytes())

    def test_master_resumes_persist_and_auto_select_by_job(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = JobApplicationService(workspace)

            frontend = service.import_master_resume(
                filename="frontend-resume.pdf",
                content=(
                    b"Anmol Noor\nFrontend developer\n"
                    b"Built React TypeScript UI systems and Chrome extension flows."
                ),
            )
            backend = service.import_master_resume(
                filename="backend-resume.pdf",
                content=(
                    b"Anmol Noor\nBackend developer\n"
                    b"Built Python FastAPI Docker APIs and service orchestration."
                ),
            )

            self.assertNotEqual(frontend.resume_id, backend.resume_id)

            restarted = JobApplicationService(workspace)
            status = restarted.master_resume_status()

            self.assertTrue(status["has_resumes"])
            self.assertEqual(len(status["resumes"]), 2)

            frontend_application = restarted.capture_job_page(
                {
                    "url": "https://example.com/jobs/frontend",
                    "company": "Frontend Co",
                    "role": "Frontend Engineer",
                    "description": "Build React TypeScript UI for Chrome extension users.",
                    "fields": [],
                    "questions": [],
                }
            )
            backend_application = restarted.capture_job_page(
                {
                    "url": "https://example.com/jobs/backend",
                    "company": "Backend Co",
                    "role": "Backend Engineer",
                    "description": "Build Python FastAPI services with Docker.",
                    "fields": [],
                    "questions": [],
                }
            )

            frontend_page = (frontend_application.path / "job-page.json").read_text()
            backend_page = (backend_application.path / "job-page.json").read_text()

            self.assertIn(frontend.resume_id, frontend_page)
            self.assertIn(backend.resume_id, backend_page)

            generated = restarted.generate_application(frontend_application.id, template="ats-basic")
            resume_text = (generated.resume_docx.with_suffix(".txt")).read_text()
            match_report = (frontend_application.path / "match-report.json").read_text()

            self.assertIn("React", resume_text)
            self.assertIn("TypeScript", resume_text)
            self.assertIn("match_percentage", match_report)

    def test_workspace_can_be_cleared(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = JobApplicationService(workspace)

            service.import_master_resume(
                filename="resume.pdf",
                content=b"Anmol Noor\nPython developer\nBuilt browser automation tools.",
            )
            application = service.capture_job_page(
                {
                    "url": "https://example.com/jobs/python-developer",
                    "company": "Acme Inc",
                    "role": "Python Developer",
                    "description": "Build browser automation services.",
                    "fields": [],
                    "questions": [],
                }
            )

            self.assertTrue((workspace / "master").exists())
            self.assertTrue((workspace / "applications" / "index.json").exists())
            self.assertTrue(application.path.exists())

            result = service.clear_workspace()

            self.assertEqual(result, {"status": "cleared"})
            self.assertEqual(service.list_application_records(), [])
            self.assertFalse((workspace / "master").exists())
            self.assertFalse((workspace / "applications" / "index.json").exists())
            self.assertFalse((workspace / "companies").exists())


if __name__ == "__main__":
    unittest.main()

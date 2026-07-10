import tempfile
import unittest
from datetime import date
from pathlib import Path

from app.service import JobApplicationService


class ApplicationArtifactsTest(unittest.TestCase):
    def test_artifacts_include_match_report_previews_and_documents(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = JobApplicationService(workspace, today=date(2026, 7, 10))
            service.import_master_resume(
                filename="resume.txt",
                content=b"Anmol Noor\nPython developer building FastAPI services and Docker tooling.",
            )
            prepared = service.prepare_application_package(
                {
                    "url": "https://example.com/jobs/python-developer",
                    "company": "Acme Inc",
                    "role": "Python Developer",
                    "description": "Build Python FastAPI services with Docker.",
                    "fields": [{"selector": "#why-us", "label": "Why us?", "type": "textarea"}],
                    "questions": ["Why us?"],
                }
            )

            artifacts = service.get_application_artifacts(prepared["application_id"])

            self.assertEqual(artifacts["application_id"], prepared["application_id"])
            self.assertIn("python", artifacts["match_report"]["matched_keywords"])
            self.assertTrue(artifacts["answers"])
            self.assertIn("Anmol Noor", artifacts["previews"]["resume"])
            self.assertIn("Acme Inc", artifacts["previews"]["cover_letter"])
            for key in ["resume_docx", "resume_pdf", "cover_letter_docx", "cover_letter_pdf"]:
                self.assertTrue(artifacts["documents"][key].startswith("/workspace/companies/"))

    def test_artifacts_are_empty_before_generation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = JobApplicationService(workspace, today=date(2026, 7, 10))
            service.import_master_resume(filename="resume.txt", content=b"Anmol Noor\nPython developer.")
            application = service.capture_job_page(
                {
                    "url": "https://example.com/jobs/python-developer",
                    "company": "Acme Inc",
                    "role": "Python Developer",
                    "description": "Build Python services.",
                }
            )

            artifacts = service.get_application_artifacts(application.id)

            self.assertIsNone(artifacts["match_report"])
            self.assertEqual(artifacts["answers"], [])
            self.assertEqual(artifacts["previews"]["resume"], "")
            self.assertEqual(artifacts["documents"]["resume_pdf"], "")

    def test_artifacts_route_is_registered_before_generic_record_route(self) -> None:
        api = (Path(__file__).resolve().parents[1] / "app" / "main.py").read_text(encoding="utf-8")
        artifacts_route = api.index('/api/tracker/applications/{record_id:path}/artifacts')
        generic_route = api.index('"/api/tracker/applications/{record_id:path}"')
        self.assertLess(artifacts_route, generic_route)


if __name__ == "__main__":
    unittest.main()

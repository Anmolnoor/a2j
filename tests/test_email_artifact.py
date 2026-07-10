import tempfile
import unittest
from datetime import date
from pathlib import Path

from app.service import JobApplicationService


RESUME = b"Anmol Noor\nPython developer building FastAPI services and Docker tooling."
JOB_PAGE = {
    "url": "https://example.com/jobs/python-developer",
    "company": "Acme Inc",
    "role": "Python Developer",
    "description": "Build Python FastAPI services. Kubernetes experience preferred.",
    "fields": [],
    "questions": [],
}


class StubEmailProvider:
    def __call__(self, job_page, profile):
        return None

    def generate_application_email(self, job_page, profile, match):
        return "Subject: Stub email subject\n\nStub email body content."


class EmailArtifactTest(unittest.TestCase):
    def test_generation_without_provider_writes_deterministic_email(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = JobApplicationService(workspace, today=date(2026, 7, 10))
            service.import_master_resume(filename="resume.txt", content=RESUME)

            prepared = service.prepare_application_package(dict(JOB_PAGE))
            email_path = service._application_path(prepared["application_id"]) / "email.txt"

            self.assertTrue(email_path.exists())
            email = email_path.read_text(encoding="utf-8")
            self.assertIn("Subject:", email)
            self.assertIn("Acme Inc", email)
            self.assertIn("Python Developer", email)
            self.assertIn("Anmol Noor", email)

    def test_artifacts_include_non_empty_email_preview(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = JobApplicationService(workspace, today=date(2026, 7, 10))
            service.import_master_resume(filename="resume.txt", content=RESUME)

            prepared = service.prepare_application_package(dict(JOB_PAGE))
            artifacts = service.get_application_artifacts(prepared["application_id"])

            self.assertTrue(artifacts["previews"]["email"])
            self.assertIn("Subject:", artifacts["previews"]["email"])

    def test_provider_email_is_written_when_available(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = JobApplicationService(
                workspace,
                today=date(2026, 7, 10),
                answer_provider=StubEmailProvider(),
            )
            service.import_master_resume(filename="resume.txt", content=RESUME)

            application = service.capture_job_page(dict(JOB_PAGE))
            generated = service.generate_application(application.id, template="ats-basic")

            email = generated.email_path.read_text(encoding="utf-8")
            self.assertIn("Stub email subject", email)
            self.assertIn("Stub email body content.", email)

    def test_deterministic_email_omits_unmatched_job_keywords(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = JobApplicationService(workspace, today=date(2026, 7, 10))
            service.import_master_resume(filename="resume.txt", content=RESUME)

            application = service.capture_job_page(dict(JOB_PAGE))
            generated = service.generate_application(application.id, template="ats-basic")
            match_report = service._load_json(generated.email_path.parent / "match-report.json")
            email = generated.email_path.read_text(encoding="utf-8").lower()

            self.assertIn("kubernetes", match_report["unsupported_keywords"])
            self.assertNotIn("kubernetes", email)
            self.assertIn("python", email)


if __name__ == "__main__":
    unittest.main()

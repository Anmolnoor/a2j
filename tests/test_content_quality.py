import tempfile
import unittest
from datetime import date
from pathlib import Path

from app.service import JobApplicationService


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_RESUME = ROOT / "templates" / "master-resume.txt"


def _make_service(workspace: Path) -> JobApplicationService:
    service = JobApplicationService(workspace, today=date(2026, 7, 10))
    service.import_master_resume("master-resume.txt", TEMPLATE_RESUME.read_bytes())
    return service


JOB_PAGE = {
    "url": "https://example.com/jobs/full-stack",
    "company": "Northlight Labs",
    "role": "Full-Stack Engineer",
    "description": "Build React and TypeScript frontends with Node and PostgreSQL backends, Docker deploys on AWS.",
    "fields": [
        {"selector": "#email", "label": "Email address", "type": "email"},
        {"selector": "#full-name", "label": "Full name", "type": "text"},
        {"selector": "#phone", "label": "Phone number", "type": "tel"},
        {"selector": "#github", "label": "GitHub profile", "type": "url"},
        {"selector": "#salary", "label": "Salary expectations", "type": "text"},
        {"selector": "#react-exp", "label": "Describe your experience with React and TypeScript", "type": "textarea"},
        {"selector": "#why-us", "label": "Why do you want to work at Northlight Labs?", "type": "textarea"},
    ],
    "questions": [],
}


class ContentQualityTest(unittest.TestCase):
    def test_template_resume_parses_contact_and_summary(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = _make_service(Path(directory))
            status = service.master_resume_status()
            profile_path = Path(status["resumes"][0]["path"])
            profile = __import__("json").loads(profile_path.read_text(encoding="utf-8"))

            self.assertEqual(profile["name"], "Anmol Noor")
            self.assertEqual(profile["contact"]["email"], "anmolnoor59@gmail.com")
            self.assertIn("github.com/Anmolnoor", profile["contact"]["links"])
            self.assertIn("Full-stack engineer", profile["summary"])
            self.assertNotIn("|", profile["summary"])
            for keyword in ["react native", "mongodb", "webrtc", "solana"]:
                self.assertIn(keyword, profile["keywords"])

    def test_generated_resume_has_contact_and_no_ats_notes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = _make_service(Path(directory))
            application = service.capture_job_page(dict(JOB_PAGE))
            service.generate_application(application.id, template="ats-basic")
            resume_text = (application.path / "resume.txt").read_text(encoding="utf-8")

            self.assertTrue(resume_text.startswith("Anmol Noor"))
            self.assertIn("anmolnoor59@gmail.com", resume_text)
            self.assertNotIn("ATS Notes", resume_text)
            self.assertNotIn("Template:", resume_text)
            self.assertIn("react", resume_text.lower())
            self.assertIn("Experience Highlights", resume_text)
            # merged skills keep unmatched resume skills too
            self.assertIn("solana", resume_text.lower())

    def test_cover_letter_keeps_paragraphs_and_mentions_company(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = _make_service(Path(directory))
            application = service.capture_job_page(dict(JOB_PAGE))
            service.generate_application(application.id, template="ats-basic")
            letter = (application.path / "cover-letter.txt").read_text(encoding="utf-8")

            self.assertIn("Northlight Labs", letter)
            self.assertIn("Full-Stack Engineer", letter)
            self.assertGreaterEqual(letter.count("\n\n"), 3, "cover letter should keep paragraph breaks")
            self.assertLessEqual(len(letter.split()), 200)

    def test_answers_fill_identity_fields_from_resume_contact(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = _make_service(Path(directory))
            application = service.capture_job_page(dict(JOB_PAGE))
            answers_path = service.generate_answers(application.id)
            answers = {item["selector"]: item["answer"] for item in __import__("json").loads(answers_path.read_text())}

            self.assertEqual(answers["#email"], "anmolnoor59@gmail.com")
            self.assertEqual(answers["#full-name"], "Anmol Noor")
            self.assertIn("github.com/Anmolnoor", answers["#github"])
            self.assertNotIn("#phone", answers, "unknown phone should be skipped, not answered with filler")
            self.assertIn("compensation", answers["#salary"])
            self.assertIn("React", answers["#react-exp"])
            self.assertIn("Northlight Labs", answers["#why-us"])


if __name__ == "__main__":
    unittest.main()

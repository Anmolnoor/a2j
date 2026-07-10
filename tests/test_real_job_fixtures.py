import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from app.service import JobApplicationService


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_RESUME = ROOT / "templates" / "master-resume.txt"
REAL_JOBS = json.loads((ROOT / "tests" / "fixtures" / "real-jobs.json").read_text(encoding="utf-8"))


class RealJobFixturesTest(unittest.TestCase):
    def test_template_resume_produces_solid_packages_for_real_jobs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = JobApplicationService(workspace, today=date(2026, 7, 10))
            service.import_master_resume("master-resume.txt", TEMPLATE_RESUME.read_bytes())

            for job in REAL_JOBS:
                with self.subTest(company=job["company"]):
                    prepared = service.prepare_application_package(
                        {
                            "url": job["applicationUrl"],
                            "company": job["company"],
                            "role": job["role"],
                            "description": job["notes"],
                            "location": job["location"],
                            "salaryRange": job["salaryRange"],
                            "fields": [],
                            "questions": [],
                        }
                    )
                    artifacts = service.get_application_artifacts(prepared["application_id"])
                    report = artifacts["match_report"]
                    resume = artifacts["previews"]["resume"]
                    letter = artifacts["previews"]["cover_letter"]

                    self.assertGreaterEqual(
                        report["match_percentage"],
                        50.0,
                        f"template resume should match {job['company']} at 50%+, got {report['match_percentage']}",
                    )
                    self.assertIn("react", report["matched_keywords"])
                    self.assertTrue(resume.startswith("Anmol Noor"))
                    self.assertIn("anmolnoor59@gmail.com", resume)
                    self.assertNotIn("ATS Notes", resume)
                    self.assertIn(job["company"], letter)
                    self.assertGreaterEqual(letter.count("\n\n"), 3)
                    self.assertEqual(prepared["record"]["status"], "ready_to_apply")

    def test_fixture_jobs_cover_sf_and_vancouver(self) -> None:
        locations = " ".join(job["location"] for job in REAL_JOBS)
        self.assertIn("San Francisco", locations)
        self.assertIn("Vancouver", locations)
        self.assertEqual(len(REAL_JOBS), 3)


if __name__ == "__main__":
    unittest.main()

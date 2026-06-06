import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from app.service import JobApplicationService


class ApplicationTrackerTest(unittest.TestCase):
    def test_application_records_persist_and_support_crud_filters(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = JobApplicationService(workspace)

            created = service.create_application_record(
                {
                    "company": "Acme Inc",
                    "role": "Frontend Engineer",
                    "status": "applied",
                    "applicationUrl": "https://example.com/jobs/frontend",
                    "resumeUrl": "/Users/anmolnoor/resumes/frontend.pdf",
                    "coverLetterUrl": "/Users/anmolnoor/resumes/acme-cover.pdf",
                    "appliedDate": "2026-06-05",
                    "nextFollowUpDate": "2026-06-12",
                    "location": "Remote",
                    "salaryRange": "$120k-$150k",
                    "source": "Company site",
                    "notes": "Needs a follow-up next week.",
                }
            )

            restarted = JobApplicationService(workspace)
            listed = restarted.list_application_records()

            self.assertEqual(len(listed), 1)
            self.assertEqual(listed[0]["id"], created["id"])
            self.assertEqual(listed[0]["company"], "Acme Inc")
            self.assertEqual(listed[0]["role"], "Frontend Engineer")
            self.assertEqual(listed[0]["status"], "applied")
            self.assertEqual(listed[0]["resumeUrl"], "/Users/anmolnoor/resumes/frontend.pdf")

            filtered = restarted.list_application_records({"query": "front", "status": "applied"})
            self.assertEqual([item["id"] for item in filtered], [created["id"]])

            updated = restarted.update_application_record(
                created["id"],
                {"status": "interviewing", "notes": "Phone screen booked."},
            )

            self.assertEqual(updated["status"], "interviewing")
            self.assertEqual(updated["notes"], "Phone screen booked.")
            self.assertEqual(updated["company"], "Acme Inc")

            restarted.delete_application_record(created["id"])
            self.assertEqual(restarted.list_application_records(), [])

    def test_captured_job_can_be_prepared_and_marked_ready_to_apply(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = JobApplicationService(workspace, today=date(2026, 6, 5))
            service.import_master_resume(
                filename="frontend-resume.pdf",
                content=b"Anmol Noor\nFrontend developer\nBuilt React TypeScript UI systems.",
            )

            prepared = service.prepare_application_package(
                {
                    "url": "https://example.com/jobs/frontend",
                    "company": "Acme Inc",
                    "role": "Frontend Engineer",
                    "description": "Build React TypeScript dashboards.",
                    "fields": [],
                    "questions": [],
                },
                template="ats-basic",
            )

            record = prepared["record"]

            self.assertEqual(record["id"], "acme-inc/2026-06-05-frontend-engineer")
            self.assertEqual(record["status"], "ready_to_apply")
            self.assertTrue(record["resumeUrl"].endswith("resume.pdf"))
            self.assertTrue(record["coverLetterUrl"].endswith("cover-letter.pdf"))
            self.assertTrue(Path(record["resumeUrl"]).exists())
            self.assertTrue(Path(record["coverLetterUrl"]).exists())
            self.assertEqual(
                service.get_application_record(record["id"])["status"],
                "ready_to_apply",
            )

    def test_creating_wishlist_record_prepares_package_and_extracts_details(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = JobApplicationService(workspace, today=date(2026, 6, 5))
            service.import_master_resume(
                filename="backend-resume.pdf",
                content=b"Anmol Noor\nBackend developer\nBuilt Python FastAPI Docker APIs.",
            )

            created = service.create_application_record(
                {
                    "company": "",
                    "role": "",
                    "status": "wishlist",
                    "applicationUrl": "https://example.com/jobs/backend",
                    "notes": (
                        "Company: Acme Robotics\n"
                        "Role: Backend Engineer\n"
                        "Location: Remote - Canada\n"
                        "Salary: $120,000 - $150,000 CAD\n"
                        "Build Python FastAPI services with Docker."
                    ),
                }
            )

            application_dir = workspace / "companies" / "acme-robotics" / "2026-06-05-backend-engineer"
            job_page = json.loads((application_dir / "job-page.json").read_text(encoding="utf-8"))

            self.assertEqual(created["id"], "acme-robotics/2026-06-05-backend-engineer")
            self.assertEqual(created["company"], "Acme Robotics")
            self.assertEqual(created["role"], "Backend Engineer")
            self.assertEqual(created["location"], "Remote - Canada")
            self.assertEqual(created["salaryRange"], "$120,000 - $150,000 CAD")
            self.assertEqual(created["status"], "ready_to_apply")
            self.assertTrue(Path(created["resumeUrl"]).exists())
            self.assertTrue(Path(created["coverLetterUrl"]).exists())
            self.assertEqual(job_page["company"], "Acme Robotics")
            self.assertIn("Python", (application_dir / "resume.txt").read_text(encoding="utf-8"))

    def test_wishlist_record_fetches_url_text_when_details_are_missing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            fetched_urls = []

            def fetch_details(url: str) -> str:
                fetched_urls.append(url)
                return (
                    "Company: Nimbus Systems\n"
                    "Role: Platform Engineer\n"
                    "Location: Vancouver, BC\n"
                    "Salary: $140k-$170k\n"
                    "Build Python GraphQL APIs."
                )

            service = JobApplicationService(
                workspace,
                today=date(2026, 6, 5),
                details_fetcher=fetch_details,
            )
            service.import_master_resume(
                filename="backend-resume.pdf",
                content=b"Anmol Noor\nBackend developer\nBuilt Python GraphQL APIs.",
            )

            created = service.create_application_record(
                {
                    "status": "wishlist",
                    "applicationUrl": "https://jobs.example.com/platform-engineer",
                    "notes": "Backend platform role.",
                }
            )

            self.assertEqual(fetched_urls, ["https://jobs.example.com/platform-engineer"])
            self.assertEqual(created["company"], "Nimbus Systems")
            self.assertEqual(created["role"], "Platform Engineer")
            self.assertEqual(created["location"], "Vancouver, BC")
            self.assertEqual(created["salaryRange"], "$140k-$170k")
            self.assertEqual(created["status"], "ready_to_apply")

    def test_existing_wishlist_records_are_processed_automatically(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = JobApplicationService(workspace, today=date(2026, 6, 5))
            service.import_master_resume(
                filename="frontend-resume.pdf",
                content=b"Anmol Noor\nFrontend developer\nBuilt React TypeScript dashboards.",
            )
            record = service.upsert_application_record(
                {
                    "id": "acme-inc/2026-06-05-frontend-engineer",
                    "company": "Acme Inc",
                    "role": "Frontend Engineer",
                    "status": "wishlist",
                    "applicationUrl": "https://example.com/jobs/frontend",
                    "notes": "Build React TypeScript dashboards.",
                    "source": "Chrome capture",
                }
            )
            application_dir = workspace / "companies" / "acme-inc" / "2026-06-05-frontend-engineer"
            application_dir.mkdir(parents=True)
            (application_dir / "job-page.json").write_text(
                json.dumps(
                    {
                        "application_id": record["id"],
                        "url": record["applicationUrl"],
                        "company": record["company"],
                        "role": record["role"],
                        "description": record["notes"],
                        "fields": [],
                        "questions": [],
                    }
                ),
                encoding="utf-8",
            )

            result = service.process_wishlist_records()
            processed = service.get_application_record(record["id"])

            self.assertEqual(result["processed_count"], 1)
            self.assertEqual(processed["status"], "ready_to_apply")
            self.assertTrue(Path(processed["resumeUrl"]).exists())
            self.assertTrue(Path(processed["coverLetterUrl"]).exists())

    def test_wishlist_records_with_old_document_paths_are_reprocessed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = JobApplicationService(workspace, today=date(2026, 6, 5))
            service.import_master_resume(
                filename="frontend-resume.pdf",
                content=b"Anmol Noor\nFrontend developer\nBuilt React TypeScript dashboards.",
            )
            record = service.upsert_application_record(
                {
                    "id": "acme-inc/2026-06-05-frontend-engineer",
                    "company": "Acme Inc",
                    "role": "Frontend Engineer",
                    "status": "wishlist",
                    "applicationUrl": "https://example.com/jobs/frontend",
                    "resumeUrl": "/old/resume.pdf",
                    "coverLetterUrl": "/old/cover-letter.pdf",
                    "notes": "Build React TypeScript dashboards.",
                    "source": "Chrome capture",
                }
            )
            application_dir = workspace / "companies" / "acme-inc" / "2026-06-05-frontend-engineer"
            application_dir.mkdir(parents=True)
            (application_dir / "job-page.json").write_text(
                json.dumps(
                    {
                        "application_id": record["id"],
                        "url": record["applicationUrl"],
                        "company": record["company"],
                        "role": record["role"],
                        "description": record["notes"],
                        "fields": [],
                        "questions": [],
                    }
                ),
                encoding="utf-8",
            )

            result = service.process_wishlist_records()
            processed = service.get_application_record(record["id"])

            self.assertEqual(result["processed_count"], 1)
            self.assertEqual(processed["status"], "ready_to_apply")
            self.assertNotEqual(processed["resumeUrl"], "/old/resume.pdf")
            self.assertNotEqual(processed["coverLetterUrl"], "/old/cover-letter.pdf")
            self.assertTrue(Path(processed["resumeUrl"]).exists())
            self.assertTrue(Path(processed["coverLetterUrl"]).exists())

    def test_pdf_export_handles_unicode_resume_text(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            application_dir = workspace / "companies" / "acme-inc" / "2026-06-05-frontend-engineer"
            application_dir.mkdir(parents=True)
            (application_dir / "resume.txt").write_text(
                "Candidate\n\nExperience\n● Built React dashboards.",
                encoding="utf-8",
            )
            (application_dir / "cover-letter.txt").write_text(
                "Dear team,\nI can help with frontend work.",
                encoding="utf-8",
            )

            exported = JobApplicationService(workspace).export_pdf("acme-inc/2026-06-05-frontend-engineer")

            self.assertTrue(exported.resume_pdf.exists())
            self.assertTrue(exported.cover_letter_pdf.exists())


if __name__ == "__main__":
    unittest.main()

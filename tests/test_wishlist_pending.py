import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from app.service import JobApplicationService


def make_service(workspace: Path) -> JobApplicationService:
    return JobApplicationService(workspace, today=date(2026, 7, 10), details_fetcher=lambda url: None)


class WishlistPendingTest(unittest.TestCase):
    def test_pending_list_returns_only_wishlist_records_with_urls(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = make_service(Path(directory))
            wishlist_with_url = service.create_application_record(
                {
                    "company": "Workday Co",
                    "role": "Engineer",
                    "status": "wishlist",
                    "applicationUrl": "https://jobs.example.com/engineer",
                }
            )
            service.create_application_record(
                {"company": "No Url Co", "role": "Engineer", "status": "wishlist"}
            )
            service.create_application_record(
                {
                    "company": "Ready Co",
                    "role": "Engineer",
                    "status": "ready_to_apply",
                    "applicationUrl": "https://jobs.example.com/ready",
                }
            )
            service.create_application_record(
                {
                    "company": "Applied Co",
                    "role": "Engineer",
                    "status": "applied",
                    "applicationUrl": "https://jobs.example.com/applied",
                }
            )

            pending = service.list_pending_wishlist_records()

            self.assertEqual(
                pending,
                [{"id": wishlist_with_url["id"], "applicationUrl": "https://jobs.example.com/engineer"}],
            )

    def test_capture_with_record_id_updates_existing_record(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            service = make_service(workspace)
            record = service.create_application_record(
                {
                    "company": "Workday Co",
                    "role": "Engineer",
                    "status": "wishlist",
                    "applicationUrl": "https://jobs.example.com/engineer",
                }
            )

            application = service.capture_job_page(
                {
                    "url": "https://jobs.example.com/engineer",
                    "company": "Workday Co",
                    "role": "Engineer",
                    "description": "Rendered SPA job description with real requirements.",
                    "fields": [],
                    "questions": [],
                    "record_id": record["id"],
                }
            )

            self.assertEqual(application.id, record["id"])
            records = service.list_application_records()
            self.assertEqual(len(records), 1)
            updated = records[0]
            self.assertEqual(updated["id"], record["id"])
            self.assertEqual(updated["status"], "wishlist")
            self.assertIn("Rendered SPA job description", updated["notes"])

            page = json.loads((application.path / "job-page.json").read_text(encoding="utf-8"))
            self.assertEqual(page["application_id"], record["id"])
            self.assertIn("Rendered SPA job description", page["description"])

    def test_capture_with_stale_record_id_falls_back_to_url_match(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = make_service(Path(directory))
            record = service.create_application_record(
                {
                    "company": "Workday Co",
                    "role": "Engineer",
                    "status": "wishlist",
                    "applicationUrl": "https://jobs.example.com/engineer",
                }
            )

            application = service.capture_job_page(
                {
                    "url": "https://jobs.example.com/engineer",
                    "company": "Workday Co",
                    "role": "Engineer",
                    "description": "Captured content.",
                    "record_id": "stale/2020-01-01-old-id",
                }
            )

            self.assertEqual(application.id, record["id"])
            self.assertEqual(len(service.list_application_records()), 1)

    def test_capture_without_record_id_behaves_as_before(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = make_service(Path(directory))
            application = service.capture_job_page(
                {
                    "url": "https://example.com/jobs/python-developer",
                    "company": "Acme Inc",
                    "role": "Python Developer",
                    "description": "Build Python services.",
                }
            )

            self.assertEqual(application.id, "acme-inc/2026-07-10-python-developer")
            records = service.list_application_records()
            self.assertEqual(len(records), 1)
            record = records[0]
            self.assertEqual(record["id"], application.id)
            self.assertEqual(record["status"], "wishlist")
            self.assertEqual(record["source"], "Chrome capture")
            self.assertEqual(record["notes"], "Build Python services.")
            self.assertTrue((application.path / "job-page.json").exists())


if __name__ == "__main__":
    unittest.main()

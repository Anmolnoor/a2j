import tempfile
import unittest
from datetime import date
from pathlib import Path

from app.service import JobApplicationService


def make_service(workspace: Path) -> JobApplicationService:
    return JobApplicationService(workspace, today=date(2026, 7, 10), details_fetcher=lambda url: None)


class BoardStatusesTest(unittest.TestCase):
    def test_new_statuses_round_trip_without_coercion(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = make_service(Path(directory))
            for status in ["response_received", "ghosted"]:
                record = service.create_application_record(
                    {"company": f"Acme {status}", "role": "Engineer", "status": status}
                )
                self.assertEqual(record["status"], status)
                stored = service.get_application_record(record["id"])
                self.assertEqual(stored["status"], status)

    def test_updating_to_each_new_status_persists_and_is_filterable(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = make_service(Path(directory))
            record = service.create_application_record(
                {"company": "Acme Inc", "role": "Engineer", "status": "applied"}
            )
            for status in ["response_received", "ghosted"]:
                updated = service.update_application_record(record["id"], {"status": status})
                self.assertEqual(updated["status"], status)
                filtered = service.list_application_records({"status": status})
                self.assertEqual([item["id"] for item in filtered], [record["id"]])

    def test_invalid_status_still_coerces_to_wishlist(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = make_service(Path(directory))
            record = service.create_application_record(
                {"company": "Acme Inc", "role": "Engineer", "status": "not-a-status"}
            )
            self.assertEqual(record["status"], "wishlist")

    def test_past_follow_up_date_is_returned_intact(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = make_service(Path(directory))
            record = service.create_application_record(
                {
                    "company": "Acme Inc",
                    "role": "Engineer",
                    "status": "applied",
                    "nextFollowUpDate": "2026-01-01",
                }
            )
            listed = service.list_application_records({"status": "applied"})
            self.assertEqual([item["id"] for item in listed], [record["id"]])
            self.assertEqual(listed[0]["status"], "applied")
            self.assertEqual(listed[0]["nextFollowUpDate"], "2026-01-01")

    def test_wishlist_package_generation_still_sets_ready_to_apply(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = make_service(Path(directory))
            service.import_master_resume(
                filename="resume.txt",
                content=b"Anmol Noor\nPython developer building FastAPI services.",
            )
            application = service.capture_job_page(
                {
                    "url": "https://example.com/jobs/python-developer",
                    "company": "Acme Inc",
                    "role": "Python Developer",
                    "description": "Build Python FastAPI services.",
                }
            )
            result = service.process_wishlist_records()
            self.assertEqual(result["processed_count"], 1)
            record = service.get_application_record(application.id)
            self.assertEqual(record["status"], "ready_to_apply")


if __name__ == "__main__":
    unittest.main()

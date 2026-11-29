import json
from unittest import TestCase

from seekspider_exchange import read_export


class ExchangeTests(TestCase):
    def test_duplicate_combines_compensation_and_description(self):
        records = [
            {"job_id": "123", "job_title": "Cloud Engineer", "area": "Sydney",
             "pay_range": "AUD 1000 per day", "work_type": "Contract"},
            {"url": "https://www.seek.com.au/job/123?tracking=sample",
             "job_title": "Cloud Engineer", "job_description": "AWS and Terraform."},
        ]
        rows, errors = read_export("\n".join(map(json.dumps, records)))
        self.assertEqual(errors, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["url"], "https://au.seek.com/job/123")
        self.assertEqual(rows[0]["salary"], "AUD 1000 per day")
        self.assertEqual(rows[0]["work_type"], "Contract")
        self.assertEqual(rows[0]["description"], "AWS and Terraform.")

    def test_invalid_link_reports_row_and_keeps_valid_offer(self):
        rows, errors = read_export(json.dumps([
            {"job_id": "123", "job_title": "Cloud Engineer", "url": "https://example.com/job/123"},
            {"Id": 456, "JobTitle": "Platform Engineer", "JobDescription": "Terraform."},
        ]))
        self.assertEqual(len(errors), 1)
        self.assertEqual(rows[0]["url"], "https://au.seek.com/job/456")

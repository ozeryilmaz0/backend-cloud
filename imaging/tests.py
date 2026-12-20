"""Tests for the image API.  Run:  python manage.py test"""

from django.test import SimpleTestCase


class HealthVersionTests(SimpleTestCase):
    def test_health_with_and_without_slash(self):
        for url in ("/health/", "/health"):
            res = self.client.get(url)
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["status"], "ok")

    def test_version_reads_version_file(self):
        res = self.client.get("/version/")
        self.assertEqual(res.status_code, 200)
        self.assertRegex(res.json()["version"], r"^\d+\.\d+\.\d+$")

"""Tests for the image API.  Run:  python manage.py test"""

import base64
import io

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from PIL import Image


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


def make_png(width=64, height=32, color=(200, 120, 40)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), color).save(buffer, format="PNG")
    return buffer.getvalue()


class ResolutionTests(SimpleTestCase):
    def test_multipart_upload_with_and_without_slash(self):
        for url in ("/get/resolution", "/get/resolution/"):
            upload = SimpleUploadedFile("a.png", make_png(), content_type="image/png")
            res = self.client.post(url, {"image": upload})
            self.assertEqual(res.status_code, 200, url)
            body = res.json()
            self.assertEqual((body["width"], body["height"]), (64, 32))
            self.assertEqual(body["format"], "PNG")
            self.assertEqual(body["mode"], "RGB")
            self.assertGreater(body["size_bytes"], 0)

    def test_json_base64_upload(self):
        payload = {"image_base64": base64.b64encode(make_png(10, 20)).decode()}
        res = self.client.post("/get/resolution", payload, content_type="application/json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual((res.json()["width"], res.json()["height"]), (10, 20))

    def test_missing_image_returns_400(self):
        res = self.client.post("/get/resolution")
        self.assertEqual(res.status_code, 400)
        self.assertIn("error", res.json())

    def test_not_an_image_returns_400(self):
        upload = SimpleUploadedFile("a.png", b"hello", content_type="image/png")
        res = self.client.post("/get/resolution", {"image": upload})
        self.assertEqual(res.status_code, 400)

    def test_bad_base64_returns_400(self):
        res = self.client.post(
            "/get/resolution", {"image_base64": "%%%"}, content_type="application/json"
        )
        self.assertEqual(res.status_code, 400)

    def test_get_is_not_allowed(self):
        self.assertEqual(self.client.get("/get/resolution").status_code, 405)

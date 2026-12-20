"""Image API views for the Digi Vincent cloud backend."""

import base64
import binascii
import io
import json
import logging

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST
from PIL import Image, UnidentifiedImageError

log = logging.getLogger("imaging")


class BadImage(ValueError):
    """The request did not contain a readable image."""


def app_version() -> str:
    try:
        return settings.APP_VERSION_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return "unknown"


def client_ip(request) -> str:
    return request.META.get("REMOTE_ADDR", "?")


def read_image_bytes(request) -> bytes:
    """Return the uploaded image bytes from multipart field "image" or JSON "image_base64"."""
    upload = request.FILES.get("image")
    if upload is not None:
        return upload.read()
    if request.content_type == "application/json":
        try:
            payload = json.loads(request.body or b"{}")
            data = payload.get("image_base64", "")
            if "," in data[:100]:  # accept data URLs: "data:image/png;base64,...."
                data = data.split(",", 1)[1]
            return base64.b64decode(data, validate=True)
        except (ValueError, AttributeError, binascii.Error) as exc:
            raise BadImage("'image_base64' is not valid base64") from exc
    raise BadImage("send the image as multipart field 'image' or JSON 'image_base64'")


def open_image(raw: bytes) -> Image.Image:
    if not raw:
        raise BadImage("the image is empty")
    try:
        image = Image.open(io.BytesIO(raw))
        image.load()
    except (UnidentifiedImageError, OSError) as exc:
        raise BadImage("the file is not a readable image") from exc
    return image


def bad_request(tag: str, request, message: str) -> JsonResponse:
    log.info("[%s] 400 %s (from %s)", tag, message, client_ip(request))
    return JsonResponse({"error": message}, status=400)


@require_GET
def health(request):
    return JsonResponse({"status": "ok", "service": "backend-cloud"})


@require_GET
def version(request):
    return JsonResponse({"app": "backend-cloud", "version": app_version()})


@csrf_exempt
@require_POST
def get_resolution(request):
    """POST /get/resolution -> width, height, format, mode and size of the image."""
    try:
        raw = read_image_bytes(request)
        image = open_image(raw)
    except BadImage as exc:
        return bad_request("resolution", request, str(exc))
    width, height = image.size
    log.info(
        "[resolution] %dx%d %s %s, %d KB from %s",
        width,
        height,
        image.format,
        image.mode,
        len(raw) // 1024,
        client_ip(request),
    )
    return JsonResponse(
        {
            "width": width,
            "height": height,
            "format": image.format,
            "mode": image.mode,
            "size_bytes": len(raw),
        }
    )

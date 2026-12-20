"""Image API views for the Digi Vincent cloud backend."""

import base64
import binascii
import io
import json
import logging

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST
from PIL import Image, UnidentifiedImageError

log = logging.getLogger("imaging")

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
# Refuse decompression bombs: 16 MP is far above the app's 512x512 paintings.
Image.MAX_IMAGE_PIXELS = 16_000_000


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
        if upload.size > MAX_UPLOAD_BYTES:
            raise BadImage("the image is too large (max 10 MB)")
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
        image = Image.open(io.BytesIO(raw))  # reads the header only
        if image.width * image.height > Image.MAX_IMAGE_PIXELS:
            raise BadImage("the image has too many pixels")
        image.load()  # decode only after the size check
    except Image.DecompressionBombError as exc:
        raise BadImage("the image has too many pixels") from exc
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


@csrf_exempt
@require_POST
def convert_grayscale(request):
    """POST /convert/grayscale -> grayscale PNG.

    With "Accept: application/json" the PNG is returned as {"image_base64": ...}.
    """
    try:
        raw = read_image_bytes(request)
        image = open_image(raw)
    except BadImage as exc:
        return bad_request("grayscale", request, str(exc))
    gray = image.convert("L")  # ITU-R 601-2 luma: L = 0.299 R + 0.587 G + 0.114 B
    buffer = io.BytesIO()
    gray.save(buffer, format="PNG", optimize=True)
    png = buffer.getvalue()
    log.info(
        "[grayscale] %dx%d %s -> PNG L, %d KB from %s",
        image.width,
        image.height,
        image.format,
        len(png) // 1024,
        client_ip(request),
    )
    if "application/json" in request.headers.get("Accept", ""):
        return JsonResponse(
            {
                "image_base64": base64.b64encode(png).decode("ascii"),
                "width": gray.width,
                "height": gray.height,
                "mode": gray.mode,
            }
        )
    return HttpResponse(png, content_type="image/png")

"""Image API views for the Digi Vincent cloud backend."""

import logging

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_GET

log = logging.getLogger("imaging")


def app_version() -> str:
    try:
        return settings.APP_VERSION_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return "unknown"


@require_GET
def health(request):
    return JsonResponse({"status": "ok", "service": "backend-cloud"})


@require_GET
def version(request):
    return JsonResponse({"app": "backend-cloud", "version": app_version()})

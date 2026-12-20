from django.urls import re_path

from . import views

# "/?$" makes the trailing slash optional, so "/health" and "/health/" both work
# (APPEND_SLASH is off, which would otherwise break POST requests without a slash).
urlpatterns = [
    re_path(r"^health/?$", views.health, name="health"),
    re_path(r"^version/?$", views.version, name="version"),
    re_path(r"^get/resolution/?$", views.get_resolution, name="get-resolution"),
    re_path(r"^convert/grayscale/?$", views.convert_grayscale, name="convert-grayscale"),
]

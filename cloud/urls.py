from django.urls import include, path

urlpatterns = [
    path("", include("imaging.urls")),
]

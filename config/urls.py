from django.contrib import admin
from django.urls import path, include
from config import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("accounts.urls")),
    path("appointments/", include("appointments.urls")),
]

handler404 = "config.views.custom_404"
handler500 = "config.views.custom_500"
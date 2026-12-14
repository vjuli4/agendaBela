from django.urls import path
from . import views_publico as v

app_name = "publico"

urlpatterns = [
    path("", v.landing, name="landing"),
    path("horarios/", v.horarios, name="horarios"),
    path("agendar/", v.agendar, name="agendar"),
    path("obrigado/", v.obrigado, name="obrigado"),
]

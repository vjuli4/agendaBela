from django.urls import path
from . import views_painel as v

app_name = "painel"

urlpatterns = [
    path("", v.dashboard, name="dashboard"),
    path("agendamentos/", v.agendamentos, name="agendamentos"),
    path("agendamentos/<int:pk>/aprovar/", v.aprovar, name="aprovar"),
    path("agendamentos/<int:pk>/recusar/", v.recusar, name="recusar"),
    path("agendamentos/<int:pk>/cancelar/", v.cancelar, name="cancelar"),
    path("servicos/", v.servicos, name="servicos"),
    path("servicos/<int:pk>/editar/", v.servico_editar, name="servico_editar"),
    path("servicos/<int:pk>/alternar/", v.servico_alternar, name="servico_alternar"),
    path("horarios/", v.horarios, name="horarios"),
    path("horarios/<int:pk>/remover/", v.horario_remover, name="horario_remover"),
    path("bloqueios/", v.bloqueios, name="bloqueios"),
    path("bloqueios/<int:pk>/remover/", v.bloqueio_remover, name="bloqueio_remover"),
    path("perfil/", v.perfil, name="perfil"),
]

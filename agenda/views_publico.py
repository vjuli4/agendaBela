from datetime import date, timedelta

from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django_ratelimit.decorators import ratelimit

from contas.models import Profissional
from .forms import AgendamentoForm
from .models import Servico
from .services import HorarioIndisponivel, criar_agendamento, horarios_livres


def _contexto_landing(prof, form):
    """Dados da página: serviços ativos e a faixa de dias (folgas ficam desabilitadas)."""
    hoje = timezone.localdate()
    dias_de_trabalho = set(prof.horarios.values_list("dia_semana", flat=True))
    dias = []
    for i in range(prof.dias_futuros_max + 1):
        d = hoje + timedelta(days=i)
        dias.append({"data": d, "ativo": d.weekday() in dias_de_trabalho})
    return {
        "prof": prof,
        "form": form,
        "servicos": prof.servicos.filter(ativo=True).order_by("nome"),
        "dias": dias,
    }


def landing(request, slug):
    prof = get_object_or_404(Profissional, slug=slug, ativo=True)
    form = AgendamentoForm(profissional=prof)
    return render(request, "publico/landing.html", _contexto_landing(prof, form))


@ratelimit(key="ip", rate="60/m", block=True)
def horarios(request, slug):
    """Fragmento HTMX: devolve os botões de horários livres."""
    prof = get_object_or_404(Profissional, slug=slug, ativo=True)
    try:
        servico = prof.servicos.get(pk=request.GET.get("servico"), ativo=True)
        dia = date.fromisoformat(request.GET.get("data", ""))
    except (Servico.DoesNotExist, ValueError, TypeError):
        return render(request, "publico/_horarios.html", {"estado": "incompleto"})

    livres = horarios_livres(prof, servico, dia)
    return render(request, "publico/_horarios.html", {"livres": livres})


@ratelimit(key="ip", rate="10/h", method="POST", block=True)
def agendar(request, slug):
    prof = get_object_or_404(Profissional, slug=slug, ativo=True)
    if request.method != "POST":
        return redirect("publico:landing", slug=slug)

    form = AgendamentoForm(request.POST, profissional=prof)
    if form.is_valid():
        try:
            criar_agendamento(
                prof,
                form.cleaned_data["servico"],
                form.cleaned_data["inicio"],
                form.cleaned_data["nome"],
                form.cleaned_data["whatsapp"],
            )
        except HorarioIndisponivel:
            form.add_error(None, "Esse horário acabou de ser reservado. Escolha outro.")
        else:
            return redirect("publico:obrigado", slug=slug)
    return render(request, "publico/landing.html", _contexto_landing(prof, form))


def obrigado(request, slug):
    prof = get_object_or_404(Profissional, slug=slug)
    return render(request, "publico/obrigado.html", {"prof": prof})

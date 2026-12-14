from datetime import time, timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms_painel import BloqueioForm, HorarioForm, PerfilForm, ServicoForm
from .models import Agendamento, Bloqueio, HorarioTrabalho, Servico
from .utils import link_whatsapp

S = Agendamento.Status


# ---------------------------------------------------------------- infraestrutura

def painel_view(view):
    """Exige login e anexa request.prof. TODA consulta do painel filtra por ela."""
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        prof = getattr(request.user, "profissional", None)
        if prof is None:
            raise PermissionDenied
        request.prof = prof
        return view(request, *args, **kwargs)
    return wrapper


def ctx(request, nav, **extra):
    """Contexto comum a todas as telas do painel (menu e contador de pendentes)."""
    pendentes = Agendamento.objects.filter(
        profissional=request.prof, status=S.PENDENTE, inicio__gte=timezone.now()
    ).count()
    return {"prof": request.prof, "nav": nav, "n_pendentes": pendentes, **extra}


def _decorar(request, itens):
    """Anexa o link de conversa no WhatsApp a cada agendamento."""
    itens = list(itens)
    for a in itens:
        a.wa_chat = link_whatsapp(
            a.cliente_whatsapp, f"Oi, {a.cliente_nome}! Aqui é da {request.prof.nome_negocio} 💖"
        )
    return itens


# ---------------------------------------------------------------- início

@painel_view
def dashboard(request):
    prof = request.prof
    agora, hoje = timezone.now(), timezone.localdate()
    base = Agendamento.objects.filter(profissional=prof).select_related("servico")
    confirmados = base.filter(status=S.CONFIRMADO)

    previsto = confirmados.filter(
        inicio__year=hoje.year, inicio__month=hoje.month
    ).aggregate(t=Sum("servico__preco"))["t"] or 0

    contexto = ctx(
        request, "inicio",
        pendentes=_decorar(request, base.filter(status=S.PENDENTE, inicio__gte=agora)[:5]),
        proximos=_decorar(request, confirmados.filter(inicio__gte=agora)[:5]),
        n_hoje=confirmados.filter(inicio__date=hoje).count(),
        n_semana=confirmados.filter(inicio__gte=agora, inicio__lt=agora + timedelta(days=7)).count(),
        previsto=previsto,
        tem_servico=prof.servicos.exists(),
        tem_horario=prof.horarios.exists(),
        link_publico=request.build_absolute_uri(reverse("publico:landing", kwargs={"slug": prof.slug})),
    )
    return render(request, "painel/dashboard.html", contexto)


# ---------------------------------------------------------------- agendamentos

@painel_view
def agendamentos(request):
    filtro = request.GET.get("f", "pendentes")
    agora = timezone.now()
    qs = Agendamento.objects.filter(profissional=request.prof).select_related("servico")

    if filtro == "confirmados":
        qs = qs.filter(status=S.CONFIRMADO, inicio__gte=agora)
        vazio = "Nenhum atendimento confirmado pela frente."
    elif filtro == "historico":
        qs = qs.filter(Q(inicio__lt=agora) | Q(status__in=[S.RECUSADO, S.CANCELADO])).order_by("-inicio")
        vazio = "O histórico aparece aqui conforme os atendimentos passam."
    else:
        filtro = "pendentes"
        qs = qs.filter(status=S.PENDENTE, inicio__gte=agora)
        vazio = "Nenhum pedido esperando resposta. Quando uma cliente agendar pelo seu link, ele aparece aqui."

    contexto = ctx(request, "agenda", filtro=filtro, vazio=vazio, lista=_decorar(request, qs[:100]))
    return render(request, "painel/agendamentos.html", contexto)


MENSAGENS = {
    "aprovar": "Oi, {nome}! Seu horário de {servico} está confirmado para {quando}. Até lá! 💖",
    "recusar": "Oi, {nome}! Infelizmente não consigo te atender em {quando} ({servico}). "
               "Podemos combinar outro horário? 💖",
    "cancelar": "Oi, {nome}! Preciso cancelar o seu horário de {servico} em {quando}. "
                "Me desculpe! Vamos remarcar? 💖",
}


def _responder(request, pk, acao, de, para):
    """Muda o status e abre o WhatsApp da cliente com a mensagem pronta."""
    ag = get_object_or_404(
        Agendamento.objects.select_related("servico"), pk=pk, profissional=request.prof
    )
    if ag.status not in de:
        messages.error(request, "Esse pedido já foi respondido.")
        return redirect("painel:agendamentos")
    ag.status = para
    ag.save(update_fields=["status"])
    texto = MENSAGENS[acao].format(
        nome=ag.cliente_nome,
        servico=ag.servico.nome,
        quando=timezone.localtime(ag.inicio).strftime("%d/%m às %H:%M"),
    )
    return redirect(link_whatsapp(ag.cliente_whatsapp, texto))


@painel_view
@require_POST
def aprovar(request, pk):
    return _responder(request, pk, "aprovar", {S.PENDENTE}, S.CONFIRMADO)


@painel_view
@require_POST
def recusar(request, pk):
    return _responder(request, pk, "recusar", {S.PENDENTE}, S.RECUSADO)


@painel_view
@require_POST
def cancelar(request, pk):
    return _responder(request, pk, "cancelar", {S.CONFIRMADO}, S.CANCELADO)


# ---------------------------------------------------------------- serviços

@painel_view
def servicos(request):
    form = ServicoForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        servico = form.save(commit=False)
        servico.profissional = request.prof
        servico.save()
        messages.success(request, "Serviço salvo.")
        return redirect("painel:servicos")
    lista = Servico.objects.filter(profissional=request.prof).order_by("-ativo", "nome")
    return render(request, "painel/servicos.html", ctx(request, "servicos", form=form, lista=lista))


@painel_view
def servico_editar(request, pk):
    servico = get_object_or_404(Servico, pk=pk, profissional=request.prof)
    form = ServicoForm(request.POST or None, request.FILES or None, instance=servico)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Serviço salvo.")
        return redirect("painel:servicos")
    return render(request, "painel/form.html", ctx(
        request, "servicos", form=form, titulo="Editar serviço",
        voltar=reverse("painel:servicos"), botao="Salvar serviço",
    ))


@painel_view
@require_POST
def servico_alternar(request, pk):
    servico = get_object_or_404(Servico, pk=pk, profissional=request.prof)
    servico.ativo = not servico.ativo
    servico.save(update_fields=["ativo"])
    messages.success(request, "Serviço reativado." if servico.ativo else "Serviço pausado.")
    return redirect("painel:servicos")


# ---------------------------------------------------------------- horários

@painel_view
def horarios(request):
    form = HorarioForm(request.POST or None, profissional=request.prof)
    if request.method == "POST" and form.is_valid():
        form.salvar()
        messages.success(request, "Faixa adicionada.")
        return redirect("painel:horarios")
    faixas = list(HorarioTrabalho.objects.filter(profissional=request.prof).order_by("dia_semana", "inicio"))
    semana = [(num, nome, [f for f in faixas if f.dia_semana == num]) for num, nome in HorarioTrabalho.DIAS]
    return render(request, "painel/horarios.html", ctx(request, "horarios", form=form, semana=semana))


@painel_view
@require_POST
def horario_remover(request, pk):
    get_object_or_404(HorarioTrabalho, pk=pk, profissional=request.prof).delete()
    messages.success(request, "Faixa removida.")
    return redirect("painel:horarios")


# ---------------------------------------------------------------- bloqueios

def _texto_bloqueio(b):
    ini, fim = timezone.localtime(b.inicio), timezone.localtime(b.fim)
    if ini.time() == time.min and fim.time() == time.min:
        ultimo = (fim - timedelta(days=1)).date()
        if ultimo == ini.date():
            return f"{ini:%d/%m}, dia inteiro"
        return f"{ini:%d/%m} a {ultimo:%d/%m}, dias inteiros"
    return f"{ini:%d/%m}, das {ini:%H:%M} às {fim:%H:%M}"


@painel_view
def bloqueios(request):
    form = BloqueioForm(request.POST or None, initial={"dia_inteiro": True})
    if request.method == "POST" and form.is_valid():
        form.salvar(request.prof)
        messages.success(request, "Período bloqueado.")
        return redirect("painel:bloqueios")
    lista = list(Bloqueio.objects.filter(profissional=request.prof, fim__gte=timezone.now()).order_by("inicio"))
    for b in lista:
        b.texto = _texto_bloqueio(b)
    return render(request, "painel/bloqueios.html", ctx(request, "bloqueios", form=form, lista=lista))


@painel_view
@require_POST
def bloqueio_remover(request, pk):
    get_object_or_404(Bloqueio, pk=pk, profissional=request.prof).delete()
    messages.success(request, "Bloqueio removido.")
    return redirect("painel:bloqueios")


# ---------------------------------------------------------------- perfil

@painel_view
def perfil(request):
    form = PerfilForm(request.POST or None, request.FILES or None, instance=request.prof)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Perfil salvo.")
        return redirect("painel:perfil")
    return render(request, "painel/perfil.html", ctx(request, "perfil", form=form))

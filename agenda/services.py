from datetime import datetime, timedelta, time
from django.db import transaction
from django.utils import timezone
from .models import HorarioTrabalho, Bloqueio, Agendamento

def _aware(dia, hora):
    return timezone.make_aware(datetime.combine(dia, hora))

def _conflita(ini, fim, intervalos):
    return any(ini < b_fim and fim > b_ini for b_ini, b_fim in intervalos)

def horarios_livres(profissional, servico, dia):
    """Retorna lista de datetimes de início disponíveis para o dia."""
    agora = timezone.now() + timedelta(hours=profissional.antecedencia_horas)
    if dia > timezone.localdate() + timedelta(days=profissional.dias_futuros_max):
        return []

    duracao = timedelta(minutes=servico.duracao_minutos)
    passo = timedelta(minutes=profissional.passo_minutos)
    dia_ini, dia_fim = _aware(dia, time.min), _aware(dia, time.min) + timedelta(days=1)

    ocupados = list(
        Agendamento.objects.filter(
            profissional=profissional,
            status__in=[Agendamento.Status.PENDENTE, Agendamento.Status.CONFIRMADO],
            inicio__lt=dia_fim, fim__gt=dia_ini,
        ).values_list("inicio", "fim")
    )
    ocupados += list(
        Bloqueio.objects.filter(profissional=profissional, inicio__lt=dia_fim, fim__gt=dia_ini)
        .values_list("inicio", "fim")
    )

    livres = []
    faixas = HorarioTrabalho.objects.filter(profissional=profissional, dia_semana=dia.weekday())
    for faixa in faixas:
        cursor, limite = _aware(dia, faixa.inicio), _aware(dia, faixa.fim)
        while cursor + duracao <= limite:
            if cursor >= agora and not _conflita(cursor, cursor + duracao, ocupados):
                livres.append(cursor)
            cursor += passo
    return sorted(livres)

class HorarioIndisponivel(Exception):
    pass

@transaction.atomic
def criar_agendamento(profissional, servico, inicio, nome, whatsapp):
    """Trava a linha da profissional para evitar dois pedidos no mesmo horário."""
    type(profissional).objects.select_for_update().get(pk=profissional.pk)
    if inicio not in horarios_livres(profissional, servico, timezone.localtime(inicio).date()):
        raise HorarioIndisponivel()
    return Agendamento.objects.create(
        profissional=profissional, servico=servico, cliente_nome=nome,
        cliente_whatsapp=whatsapp, inicio=inicio,
        fim=inicio + timedelta(minutes=servico.duracao_minutos),
    )
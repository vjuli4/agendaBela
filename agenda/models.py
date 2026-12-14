from django.db import models
from contas.models import Profissional

class Servico(models.Model):
    profissional = models.ForeignKey(Profissional, on_delete=models.CASCADE, related_name="servicos")
    nome = models.CharField(max_length=100)
    descricao = models.CharField(max_length=200, blank=True)
    foto = models.ImageField(upload_to="servicos/", blank=True)
    preco = models.DecimalField(max_digits=8, decimal_places=2)
    duracao_minutos = models.PositiveSmallIntegerField()
    ativo = models.BooleanField(default=True)

    def __str__(self):
        return self.nome

class HorarioTrabalho(models.Model):
    """Permite várias faixas no mesmo dia (ex.: 9-12 e 14-18, com almoço)."""
    DIAS = [(0, "Segunda"), (1, "Terça"), (2, "Quarta"), (3, "Quinta"),
            (4, "Sexta"), (5, "Sábado"), (6, "Domingo")]
    profissional = models.ForeignKey(Profissional, on_delete=models.CASCADE, related_name="horarios")
    dia_semana = models.PositiveSmallIntegerField(choices=DIAS)
    inicio = models.TimeField()
    fim = models.TimeField()

class Bloqueio(models.Model):
    """Folgas, feriados, consultas pessoais."""
    profissional = models.ForeignKey(Profissional, on_delete=models.CASCADE, related_name="bloqueios")
    inicio = models.DateTimeField()
    fim = models.DateTimeField()
    motivo = models.CharField(max_length=100, blank=True)

class Agendamento(models.Model):
    class Status(models.TextChoices):
        PENDENTE = "P", "Pendente"
        CONFIRMADO = "C", "Confirmado"
        RECUSADO = "R", "Recusado"
        CANCELADO = "X", "Cancelado"

    profissional = models.ForeignKey(Profissional, on_delete=models.CASCADE, related_name="agendamentos")
    servico = models.ForeignKey(Servico, on_delete=models.PROTECT)
    cliente_nome = models.CharField(max_length=100)
    cliente_whatsapp = models.CharField(max_length=15)
    inicio = models.DateTimeField()
    fim = models.DateTimeField()
    status = models.CharField(max_length=1, choices=Status.choices, default=Status.PENDENTE)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["profissional", "inicio"])]
        ordering = ["inicio"]
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

SLUGS_RESERVADOS = {"admin", "login", "logout", "api", "painel", "cadastro",
                    "static", "media", "contato", "planos", "sobre", "conta", "entrar", "sair"}

def validar_slug(valor):
    if valor.lower() in SLUGS_RESERVADOS:
        raise ValidationError("Este endereço não está disponível.")

class Profissional(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name="profissional")
    nome_negocio = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, validators=[validar_slug])
    whatsapp = models.CharField(max_length=15, help_text="Somente números com DDD")
    bio = models.CharField(max_length=200, blank=True)
    foto = models.ImageField(upload_to="fotos/", blank=True)
    cor_primaria = models.CharField(max_length=7, default="#D6336C")
    passo_minutos = models.PositiveSmallIntegerField(default=30)
    antecedencia_horas = models.PositiveSmallIntegerField(default=2)
    dias_futuros_max = models.PositiveSmallIntegerField(default=30)
    ativo = models.BooleanField(default=True)  # controla assinatura
    criado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nome_negocio
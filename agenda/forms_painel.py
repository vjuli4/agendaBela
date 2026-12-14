import re
from datetime import datetime, time, timedelta

from django import forms
from django.core.files.uploadedfile import UploadedFile
from django.utils import timezone

from contas.models import Profissional
from .models import Bloqueio, HorarioTrabalho, Servico


def _digitos_whatsapp(valor):
    numero = "".join(c for c in valor if c.isdigit())
    if not 10 <= len(numero) <= 11:
        raise forms.ValidationError("Informe o WhatsApp com DDD.")
    return numero


def _aware(dia, hora):
    return timezone.make_aware(datetime.combine(dia, hora))


class ServicoForm(forms.ModelForm):
    class Meta:
        model = Servico
        fields = ["foto", "nome", "descricao", "preco", "duracao_minutos"]
        labels = {
            "foto": "Foto do serviço (opcional)",
            "nome": "Nome do serviço",
            "descricao": "Descrição (opcional)",
            "preco": "Preço (R$)",
            "duracao_minutos": "Duração (minutos)",
        }
        widgets = {
            "foto": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "preco": forms.NumberInput(attrs={"step": "0.01", "min": "0", "inputmode": "decimal"}),
            "duracao_minutos": forms.NumberInput(attrs={"step": "5", "min": "5", "max": "720"}),
        }

    def clean_foto(self):
        foto = self.cleaned_data.get("foto")
        if isinstance(foto, UploadedFile) and foto.size > 3 * 1024 * 1024:
            raise forms.ValidationError("A foto pode ter no máximo 3 MB.")
        return foto

    def clean_preco(self):
        preco = self.cleaned_data["preco"]
        if preco < 0:
            raise forms.ValidationError("O preço não pode ser negativo.")
        return preco

    def clean_duracao_minutos(self):
        minutos = self.cleaned_data["duracao_minutos"]
        if not 5 <= minutos <= 720:
            raise forms.ValidationError("Informe uma duração entre 5 e 720 minutos.")
        return minutos


class HorarioForm(forms.Form):
    """Cria a mesma faixa de horário para vários dias de uma vez."""

    dias = forms.MultipleChoiceField(
        choices=HorarioTrabalho.DIAS,
        error_messages={"required": "Marque pelo menos um dia da semana."},
    )
    inicio = forms.TimeField(label="Das", widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"))
    fim = forms.TimeField(label="Até", widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"))

    def __init__(self, *args, profissional, **kwargs):
        super().__init__(*args, **kwargs)
        self.profissional = profissional

    def clean(self):
        dados = super().clean()
        dias, inicio, fim = dados.get("dias"), dados.get("inicio"), dados.get("fim")
        if dias and inicio and fim:
            if fim <= inicio:
                raise forms.ValidationError("O horário final precisa ser depois do inicial.")
            nomes = dict(HorarioTrabalho.DIAS)
            for d in dias:
                cruza = HorarioTrabalho.objects.filter(
                    profissional=self.profissional, dia_semana=int(d), inicio__lt=fim, fim__gt=inicio
                ).exists()
                if cruza:
                    raise forms.ValidationError(
                        f"Já existe uma faixa na {nomes[int(d)].lower()} que cruza com esse período."
                    )
        return dados

    def salvar(self):
        d = self.cleaned_data
        HorarioTrabalho.objects.bulk_create([
            HorarioTrabalho(profissional=self.profissional, dia_semana=int(dia), inicio=d["inicio"], fim=d["fim"])
            for dia in d["dias"]
        ])


class BloqueioForm(forms.Form):
    dia = forms.DateField(label="Dia", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    dia_inteiro = forms.BooleanField(required=False, label="Dia inteiro")
    ate_dia = forms.DateField(
        required=False, label="Até o dia (opcional)",
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        help_text="Para férias, escolha o último dia.",
    )
    hora_inicio = forms.TimeField(required=False, label="Das", widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"))
    hora_fim = forms.TimeField(required=False, label="Até", widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"))
    motivo = forms.CharField(required=False, max_length=100, label="Motivo (opcional)")

    def clean(self):
        d = super().clean()
        dia = d.get("dia")
        if not dia:
            return d
        if d.get("dia_inteiro"):
            ultimo = d.get("ate_dia") or dia
            if ultimo < dia:
                self.add_error("ate_dia", "Escolha um dia igual ou depois do primeiro.")
                return d
            d["_inicio"] = _aware(dia, time.min)
            d["_fim"] = _aware(ultimo + timedelta(days=1), time.min)
        else:
            hi, hf = d.get("hora_inicio"), d.get("hora_fim")
            if not (hi and hf):
                raise forms.ValidationError("Informe o horário inicial e final, ou marque “Dia inteiro”.")
            if hf <= hi:
                raise forms.ValidationError("O horário final precisa ser depois do inicial.")
            d["_inicio"], d["_fim"] = _aware(dia, hi), _aware(dia, hf)
        return d

    def salvar(self, profissional):
        d = self.cleaned_data
        return Bloqueio.objects.create(
            profissional=profissional, inicio=d["_inicio"], fim=d["_fim"], motivo=d.get("motivo", "")
        )


class PerfilForm(forms.ModelForm):
    passo_minutos = forms.TypedChoiceField(
        label="Intervalo entre horários",
        choices=[(15, "15 minutos"), (30, "30 minutos"), (45, "45 minutos"), (60, "1 hora")],
        coerce=int,
        help_text="De quanto em quanto tempo um novo horário aparece para a cliente.",
    )

    class Meta:
        model = Profissional
        fields = ["nome_negocio", "bio", "whatsapp", "foto", "cor_primaria",
                  "passo_minutos", "antecedencia_horas", "dias_futuros_max"]
        labels = {
            "nome_negocio": "Nome do seu negócio",
            "bio": "Frase de apresentação",
            "whatsapp": "WhatsApp (com DDD)",
            "cor_primaria": "Cor da sua página",
            "antecedencia_horas": "Antecedência mínima (horas)",
            "dias_futuros_max": "Quantos dias à frente abrir a agenda",
        }
        help_texts = {
            "antecedencia_horas": "Evita pedidos para daqui a poucos minutos.",
            "dias_futuros_max": "Entre 1 e 60 dias.",
        }
        widgets = {
            "whatsapp": forms.TextInput(attrs={"data-mask": "telefone", "inputmode": "numeric", "autocomplete": "tel-national"}),
            "cor_primaria": forms.TextInput(attrs={"type": "color"}),
            "antecedencia_horas": forms.NumberInput(attrs={"min": "0", "max": "72"}),
            "dias_futuros_max": forms.NumberInput(attrs={"min": "1", "max": "60"}),
        }

    def clean_whatsapp(self):
        return _digitos_whatsapp(self.cleaned_data["whatsapp"])

    def clean_cor_primaria(self):
        cor = self.cleaned_data["cor_primaria"].strip()
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", cor):
            raise forms.ValidationError("Escolha uma cor válida.")
        return cor

    def clean_dias_futuros_max(self):
        dias = self.cleaned_data["dias_futuros_max"]
        if not 1 <= dias <= 60:
            raise forms.ValidationError("Informe entre 1 e 60 dias.")
        return dias

    def clean_antecedencia_horas(self):
        horas = self.cleaned_data["antecedencia_horas"]
        if not 0 <= horas <= 72:
            raise forms.ValidationError("Informe entre 0 e 72 horas.")
        return horas

    def clean_foto(self):
        foto = self.cleaned_data.get("foto")
        if isinstance(foto, UploadedFile) and foto.size > 3 * 1024 * 1024:
            raise forms.ValidationError("A foto pode ter no máximo 3 MB.")
        return foto

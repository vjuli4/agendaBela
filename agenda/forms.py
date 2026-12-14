from django import forms
from .models import Servico


class AgendamentoForm(forms.Form):
    servico = forms.ModelChoiceField(
        queryset=Servico.objects.none(),
        error_messages={"required": "Escolha um serviço.", "invalid_choice": "Esse serviço não está disponível."},
    )
    inicio = forms.DateTimeField(
        error_messages={"required": "Escolha um horário.", "invalid": "Horário inválido."},
    )
    nome = forms.CharField(max_length=100, error_messages={"required": "Informe seu nome."})
    whatsapp = forms.CharField(max_length=15, error_messages={"required": "Informe seu WhatsApp."})
    consentimento = forms.BooleanField(
        error_messages={"required": "Marque a caixa de concordância para continuar."},
    )

    def __init__(self, *args, profissional, **kwargs):
        super().__init__(*args, **kwargs)
        # Só aparecem serviços ativos da profissional dona da página
        self.fields["servico"].queryset = Servico.objects.filter(
            profissional=profissional, ativo=True
        )

    def clean_whatsapp(self):
        numero = "".join(c for c in self.cleaned_data["whatsapp"] if c.isdigit())
        if not 10 <= len(numero) <= 11:
            raise forms.ValidationError("Informe o WhatsApp com DDD.")
        return numero

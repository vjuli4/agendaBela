from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.db import transaction

from .models import Profissional, validar_slug

User = get_user_model()


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "E-mail"
        self.fields["username"].widget.attrs.update({"autocomplete": "email", "autofocus": True})
        self.fields["password"].label = "Senha"

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()


class CadastroForm(forms.Form):
    nome_negocio = forms.CharField(
        label="Nome do seu negócio", max_length=100,
        widget=forms.TextInput(attrs={"placeholder": "Ex.: Maria Nail Designer", "autofocus": True}),
    )
    slug = forms.SlugField(
        label="Seu endereço", min_length=3, max_length=50,
        widget=forms.TextInput(attrs={
            "data-slug-de": "#id_nome_negocio", "autocapitalize": "none",
            "autocomplete": "off", "placeholder": "maria-nails",
        }),
    )
    whatsapp = forms.CharField(
        label="WhatsApp (com DDD)", max_length=15,
        widget=forms.TextInput(attrs={
            "data-mask": "telefone", "inputmode": "numeric",
            "autocomplete": "tel-national", "placeholder": "(84) 99999-9999",
        }),
    )
    email = forms.EmailField(label="E-mail", max_length=150, widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    senha = forms.CharField(label="Senha", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    def clean_slug(self):
        slug = self.cleaned_data["slug"].lower()
        validar_slug(slug)
        if Profissional.objects.filter(slug__iexact=slug).exists():
            raise forms.ValidationError("Este endereço não está disponível.")
        return slug

    def clean_whatsapp(self):
        numero = "".join(c for c in self.cleaned_data["whatsapp"] if c.isdigit())
        if not 10 <= len(numero) <= 11:
            raise forms.ValidationError("Informe o WhatsApp com DDD.")
        return numero

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError("Já existe uma conta com esse e-mail.")
        return email

    def clean_senha(self):
        senha = self.cleaned_data["senha"]
        validate_password(senha)
        return senha

    @transaction.atomic
    def salvar(self):
        d = self.cleaned_data
        user = User.objects.create_user(username=d["email"], email=d["email"], password=d["senha"])
        Profissional.objects.create(
            user=user, nome_negocio=d["nome_negocio"], slug=d["slug"], whatsapp=d["whatsapp"]
        )
        return user

from django.contrib.auth import get_user_model
from django.test import TestCase

from .forms import CadastroForm
from .models import Profissional


class CadastroFormTests(TestCase):
    def dados_validos(self, **overrides):
        dados = {
            "nome_negocio": "Estudio Exemplo",
            "slug": "estudio-exemplo",
            "whatsapp": "(11) 99999-9999",
            "email": "profissional@example.com",
            "senha": "vZ9!pQ2#rT7@kL",
        }
        dados.update(overrides)
        return dados

    def test_cadastro_cria_usuario_e_perfil_profissional(self):
        form = CadastroForm(data=self.dados_validos())
        self.assertTrue(form.is_valid(), form.errors)

        user = form.salvar()

        self.assertEqual(user.email, "profissional@example.com")
        self.assertEqual(user.username, "profissional@example.com")
        self.assertTrue(Profissional.objects.filter(user=user, slug="estudio-exemplo").exists())

    def test_cadastro_rejeita_slug_reservado(self):
        form = CadastroForm(data=self.dados_validos(slug="painel"))

        self.assertFalse(form.is_valid())
        self.assertIn("slug", form.errors)

    def test_cadastro_rejeita_email_ja_utilizado(self):
        get_user_model().objects.create_user(
            username="profissional@example.com",
            email="profissional@example.com",
            password="senha-segura-123",
        )
        form = CadastroForm(data=self.dados_validos())

        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

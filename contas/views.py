from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django_ratelimit.decorators import ratelimit

from .forms import CadastroForm, LoginForm


class Entrar(LoginView):
    template_name = "contas/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


@ratelimit(key="ip", rate="10/h", method="POST", block=True)
def cadastro(request):
    if request.user.is_authenticated:
        return redirect("painel:dashboard")
    form = CadastroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.salvar()
        login(request, user)
        return redirect("painel:dashboard")
    return render(request, "contas/cadastro.html", {"form": form})

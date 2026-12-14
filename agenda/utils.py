from urllib.parse import quote


def link_whatsapp(numero, mensagem):
    """Gera um link wa.me com a mensagem já preenchida."""
    numero = "".join(c for c in numero if c.isdigit())
    if not numero.startswith("55"):
        numero = "55" + numero
    return f"https://wa.me/{numero}?text={quote(mensagem)}"
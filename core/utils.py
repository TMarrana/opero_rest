from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError

# Os meses em português escrevem-se com minúscula; o filtro `date:"F"` do
# Django dá-os com maiúscula («Vendas de Novembro»).
MESES = (
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
)


def nome_do_mes(dia):
    """«novembro» para qualquer dia de novembro."""
    return MESES[dia.month - 1]


def data(valor, formato):
    """O filtro `date` do Django, com os meses em minúscula (F, M, N, E, b):
    «18 set 2026», «sábado, 7 de novembro» (o dia da semana fica como o
    Django o escreve; use capfirst no início de uma frase)."""
    from django.utils.dateformat import format as formatar

    if not valor:
        return ""
    texto = formatar(valor, formato)
    for codigo in ("F", "E", "N", "M", "b"):
        nome = formatar(valor, codigo)
        if nome:
            texto = texto.replace(nome, nome.lower())
    return texto


def data_do_texto(texto):
    """Uma data AAAA-MM-DD vinda do endereço, ou None se faltar, estiver mal
    escrita ou não existir (31 de fevereiro): um link mexido à mão nunca dá
    erro 500."""
    from django.utils.dateparse import parse_date

    try:
        return parse_date(texto or "")
    except ValueError:
        return None


def mes_do_texto(texto):
    """O primeiro dia do mês de um ?mes=AAAA-MM, ou None se faltar ou não
    for um mês (2026-13)."""
    import datetime

    try:
        return datetime.datetime.strptime(str(texto or ""), "%Y-%m").date()
    except ValueError:
        return None


def id_do_texto(texto):
    """Um id vindo do endereço, ainda em texto (os templates comparam-no com
    `pk|stringformat:"s"`), ou "" se não for um número."""
    texto = str(texto or "").strip()
    return texto if texto.isdigit() else ""


def restaurant_scope(request, qs, field="restaurant"):
    """
    Restringe um queryset à casa ativa do pedido (Fase 9). Sem casa ativa
    não devolve nada: um utilizador sem acesso a nenhuma casa não vê os
    dados de todas.
    """
    if request.restaurant is None:
        return qs.none()
    return qs.filter(**{field: request.restaurant.pk})


def workers_scope(request, qs):
    """Os trabalhadores da casa ativa: os da casa principal e os que vêm de
    outra casa do grupo (Fase 9). Para a ficha, as férias e o fecho do mês,
    que são da casa principal, usar `restaurant_scope`."""
    if request.restaurant is None:
        return qs.none()
    return qs.in_restaurant(request.restaurant)


def parse_decimal(texto, campo="O valor"):
    """Um número escrito à portuguesa (vírgula decimal) ou com ponto. Vazio
    dá None."""
    texto = (texto or "").strip().replace(" ", "").replace(",", ".")
    if not texto:
        return None
    try:
        valor = Decimal(texto)
    except InvalidOperation as exc:
        raise ValidationError(f"{campo} «{texto}» não é um número.") from exc
    if valor < 0:
        raise ValidationError(f"{campo} não pode ser negativo.")
    return valor

"""Um endereço mexido à mão, ou um link antigo, nunca dá erro 500: uma data
que não existe (31 de fevereiro) ou um id que não é número contam como
filtro em falta, e uma célula com uma data inválida dá 404."""
import pytest
from django.urls import reverse

from workers.models import Worker

pytestmark = pytest.mark.django_db

DATA_INEXISTENTE = "2026-02-31"


@pytest.fixture
def marta(restaurant):
    return Worker.objects.create(restaurant=restaurant, full_name="Marta Silva")


@pytest.mark.parametrize(
    "pagina,query",
    [
        ("attendance:dia", {"dia": DATA_INEXISTENTE}),
        ("attendance:dia", {"dia": DATA_INEXISTENTE, "exportar": "csv"}),
        ("shifts:planeador", {"semana": DATA_INEXISTENTE}),
        ("shifts:planeador", {"area": "abc"}),
        ("shifts:planeador", {"area": "abc", "exportar": "csv"}),
        ("inventory:historico", {"de": DATA_INEXISTENTE, "ate": "2026-13-01"}),
        ("inventory:historico", {"artigo": "abc"}),
        ("inventory:lista", {"categoria": "abc"}),
        ("inventory:contagem", {"categoria": "abc"}),
        ("vacations:lista", {"trabalhador": "abc"}),
        ("vacations:lista", {"trabalhador": "abc", "exportar": "csv"}),
        ("purchasing:rececao_nova", {"fornecedor": "abc"}),
        ("recipes:nova", {"produto": "abc"}),
    ],
)
def test_filtro_invalido_no_endereco_nao_da_erro(client, manager, pagina, query):
    client.force_login(manager)
    assert client.get(reverse(pagina), query).status_code == 200


def test_acrescentar_registo_com_dia_inexistente(client, manager, marta):
    client.force_login(manager)
    resp = client.get(reverse("attendance:acrescentar", args=[marta.pk]), {"dia": DATA_INEXISTENTE})
    assert resp.status_code == 200


@pytest.mark.parametrize("pagina", ["shifts:celula", "vacations:celula"])
@pytest.mark.parametrize("dia", ["xx", DATA_INEXISTENTE])
def test_celula_com_data_invalida_da_404(client, manager, marta, pagina, dia):
    client.force_login(manager)
    url = reverse(pagina, args=[marta.pk, dia])
    assert client.get(url).status_code == 404
    assert client.post(url, {"acao": "folga"}).status_code == 404

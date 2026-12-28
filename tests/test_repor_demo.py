"""A base de demonstração (teste.opero.com.pt): o `demo` com endereço e
palavra-passe à escolha, e o `repor_demo`, que só corre numa base `*_demo`."""
import re
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from accounts.models import User
from core.models import Organization, Restaurant


def _demo(**opcoes):
    call_command("demo", verbosity=0, forcar=True, stdout=StringIO(), **opcoes)


def test_demo_com_endereco_poe_o_endereco_no_grupo(db):
    _demo(endereco="teste")
    _demo(endereco="teste")
    assert Organization.objects.count() == 1
    assert Organization.objects.get().subdomain == "teste"


def test_demo_recusa_endereco_reservado(db):
    with pytest.raises(CommandError, match="endereço"):
        _demo(endereco="www")
    assert not Restaurant.objects.exists()


def test_demo_usa_a_palavra_passe_dada(db):
    _demo(password="outra-palavra-123")
    assert User.objects.get(email="gerente@tasca.pt").check_password("outra-palavra-123")
    assert User.objects.get(email="dono@tasca.pt").check_password("outra-palavra-123")


def test_demo_sem_opcoes_mantem_demo1234(db, monkeypatch):
    monkeypatch.delenv("OPERO_DEMO_PASSWORD", raising=False)
    _demo()
    assert User.objects.get(email="gerente@tasca.pt").check_password("demo1234")


def test_demo_le_a_palavra_passe_do_ambiente(db, monkeypatch):
    monkeypatch.setenv("OPERO_DEMO_PASSWORD", "do-ambiente-123")
    _demo()
    assert User.objects.get(email="gerente@tasca.pt").check_password("do-ambiente-123")


# --- repor_demo -------------------------------------------------------------

from core.management.commands import repor_demo  # noqa: E402


@pytest.fixture
def base_de_demonstracao(monkeypatch):
    """A base dos testes nao acaba em `_demo`: finge-se que acaba."""
    monkeypatch.setattr(repor_demo, "eh_base_de_demonstracao", lambda nome: True)


@pytest.mark.parametrize(
    ("nome", "esperado"),
    [
        ("opero_demo", True),
        ("/srv/dados/opero_demo", True),
        ("opero", False),
        ("demo", False),
        ("opero_demonstracao", False),
        ("opero_demo_antiga", False),
    ],
)
def test_eh_base_de_demonstracao(nome, esperado):
    assert repor_demo.eh_base_de_demonstracao(nome) is esperado


def test_repor_demo_recusa_a_base_que_nao_e_de_demonstracao(db):
    Organization.objects.create(name="Real")
    with pytest.raises(CommandError, match="_demo"):
        call_command("repor_demo", stdout=StringIO())
    assert Organization.objects.filter(name="Real").exists()


def test_repor_demo_deixa_so_a_demonstracao(db, base_de_demonstracao, monkeypatch):
    monkeypatch.setenv("OPERO_DEMO_PASSWORD", "palavra-de-teste-1")
    Organization.objects.create(name="Resto")
    call_command("repor_demo", stdout=StringIO())
    assert list(Organization.objects.values_list("subdomain", flat=True)) == ["teste"]
    assert User.objects.get(email="gerente@tasca.pt").check_password("palavra-de-teste-1")


def test_repor_demo_duas_vezes_seguidas(db, base_de_demonstracao, monkeypatch):
    monkeypatch.setenv("OPERO_DEMO_PASSWORD", "palavra-de-teste-1")
    call_command("repor_demo", stdout=StringIO())
    call_command("repor_demo", stdout=StringIO())
    assert Restaurant.objects.filter(slug="tasca-da-esquina").count() == 1
    assert Restaurant.objects.filter(slug="tasca-da-ribeira").count() == 1
    assert Organization.objects.count() == 1


def test_repor_demo_gera_e_imprime_a_palavra_passe(db, base_de_demonstracao, monkeypatch):
    monkeypatch.delenv("OPERO_DEMO_PASSWORD", raising=False)
    saida = StringIO()
    call_command("repor_demo", stdout=saida)
    palavra = re.search(r"Palavra-passe: (\S+)", saida.getvalue()).group(1)
    assert palavra != "demo1234"
    assert User.objects.get(email="gerente@tasca.pt").check_password(palavra)


def test_repor_demo_nao_imprime_a_palavra_passe_do_ambiente(db, base_de_demonstracao, monkeypatch):
    monkeypatch.setenv("OPERO_DEMO_PASSWORD", "palavra-de-teste-1")
    saida = StringIO()
    call_command("repor_demo", stdout=saida)
    assert "palavra-de-teste-1" not in saida.getvalue()


# --- achados da revisao final -----------------------------------------------


def test_demo_publico_nao_faz_superutilizador_o_admin(db):
    """Com um endereco (a demonstracao partilhada) o admin da Tasca nao e
    superutilizador: quem recebe a palavra-passe nao pode mexer nos grupos."""
    _demo(endereco="teste")
    admin = User.objects.get(email="admin@tasca.pt")
    assert not admin.is_superuser and not admin.is_staff


def test_demo_de_desenvolvimento_mantem_o_admin_superutilizador(db):
    _demo()
    admin = User.objects.get(email="admin@tasca.pt")
    assert admin.is_superuser and admin.is_staff


def test_repor_demo_retira_o_superutilizador_de_uma_demo_antiga(db, base_de_demonstracao, monkeypatch):
    monkeypatch.setenv("OPERO_DEMO_PASSWORD", "palavra-de-teste-1")
    _demo()  # como no desenvolvimento: admin superutilizador
    call_command("repor_demo", stdout=StringIO())
    assert not User.objects.get(email="admin@tasca.pt").is_superuser


def test_repor_demo_limpa_a_cache(db, base_de_demonstracao, monkeypatch):
    from django.core.cache import cache

    monkeypatch.setenv("OPERO_DEMO_PASSWORD", "palavra-de-teste-1")
    cache.set("tentativas-falhadas", 5)
    call_command("repor_demo", stdout=StringIO())
    assert cache.get("tentativas-falhadas") is None


@pytest.mark.parametrize("opcao", ["dbname", "service"])
def test_repor_demo_recusa_opcoes_que_mudam_a_base(db, monkeypatch, opcao):
    """Um `?dbname=opero` no DATABASE_URL sobrepoe-se ao NAME: a guarda tem de o ver."""
    from django.db import connection

    monkeypatch.setitem(connection.settings_dict, "NAME", "opero_demo")
    monkeypatch.setitem(connection.settings_dict, "OPTIONS", {opcao: "opero"})
    Organization.objects.create(name="Real")
    with pytest.raises(CommandError, match=opcao):
        call_command("repor_demo", stdout=StringIO())
    assert Organization.objects.filter(name="Real").exists()

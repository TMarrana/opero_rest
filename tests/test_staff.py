"""Fase 7: quiosque do tablet partilhado (nome → código → ação) e app do
colaborador sem botão de ponto. Também o que ficou da Fase 3: histórico,
férias, PWA e dashboard."""
import datetime
import re

import pytest
from django.core import signing
from django.urls import NoReverseMatch, reverse
from django.utils import timezone

from accounts.models import User
from accounts.services import dar_acesso
from accounts.views import DEVICE_COOKIE
from attendance.models import CorrectionRequest, TimeEntry
from attendance.services import decide_correction, open_shift
from core.middleware import SESSION_KEY
from core.models import Restaurant, WorkArea
from kiosk import views as kiosk_views
from shifts.models import Shift
from vacations.models import VacationRequest
from workers.models import Worker

from .quiosque import ativar_tablet, escrever_codigo, picar

pytestmark = pytest.mark.django_db

H = datetime.timedelta(hours=1)


@pytest.fixture
def marta(restaurant, staff_user):
    w = Worker.objects.create(restaurant=restaurant, full_name="Marta Silva", job_title="sala", user=staff_user)
    w.set_kiosk_code("2468")
    return w


@pytest.fixture
def rui(restaurant):
    """Sem conta da app: pica no tablet na mesma."""
    w = Worker.objects.create(restaurant=restaurant, full_name="Rui Costa")
    w.set_kiosk_code("1122")
    return w


@pytest.fixture
def tablet(client, manager):
    ativar_tablet(client, manager)
    return client


def _turno_publicado(worker, inicio, horas=4):
    return Shift.objects.create(
        restaurant=worker.restaurant,
        worker=worker,
        start_at=inicio,
        end_at=inicio + horas * H,
        state=Shift.State.PUBLICADO,
    )


class TestQuiosqueAcesso:
    def test_dispositivo_nao_ativado_bloqueia(self, client, marta):
        for url in [reverse("kiosk:inicio"), reverse("kiosk:codigo", args=[marta.pk])]:
            resp = client.get(url)
            assert resp.status_code == 403
            assert "não está ativado" in resp.content.decode()

    def test_lista_so_tem_ativos_com_codigo_do_restaurante(self, tablet, restaurant, marta):
        Worker.objects.create(restaurant=restaurant, full_name="Sem Código")
        inativo = Worker.objects.create(restaurant=restaurant, full_name="Saiu da Casa", is_active=False)
        inativo.set_kiosk_code("9999")
        outra = Restaurant.objects.create(name="Outra Casa", slug="outra-casa")
        alheio = Worker.objects.create(restaurant=outra, full_name="De Outra Casa")
        alheio.set_kiosk_code("9999")
        corpo = tablet.get(reverse("kiosk:inicio")).content.decode()
        assert "Marta Silva" in corpo
        for nome in ["Sem Código", "Saiu da Casa", "De Outra Casa"]:
            assert nome not in corpo
        assert tablet.get(reverse("kiosk:codigo", args=[alheio.pk])).status_code == 404

    @pytest.mark.parametrize("antigo", [{"por": 1}, {"por": 1, "partilhado": False}, {"partilhado": True, "area": None}])
    def test_cookie_antigo_sem_casa_tem_de_ser_ativado_de_novo(self, client, manager, marta, antigo):
        """Os cookies de antes da Fase 7 e os do modo pessoal não trazem a casa."""
        antigo = {**antigo, "por": manager.pk} if "por" in antigo else antigo
        client.cookies[DEVICE_COOKIE] = signing.dumps(antigo, salt=DEVICE_COOKIE)
        assert client.get(reverse("kiosk:inicio")).status_code == 403

    def test_cookie_do_tablet_so_leva_a_casa_e_a_area(self, client, manager, restaurant):
        client.force_login(manager)
        resp = client.post(reverse("accounts:dispositivo"))
        info = signing.loads(resp.cookies[DEVICE_COOKIE].value, salt=DEVICE_COOKIE)
        assert info == {"restaurante": restaurant.pk, "area": None}

    def test_pagina_do_dispositivo_sem_modo_pessoal(self, client, manager):
        client.force_login(manager)
        client.post(reverse("accounts:dispositivo"))
        corpo = client.get(reverse("accounts:dispositivo")).content.decode()
        assert "Ativado" in corpo and "/quiosque/" in corpo
        assert "Uma só pessoa" not in corpo


class TestQuiosqueCodigo:
    def test_codigo_errado(self, tablet, marta):
        resp = escrever_codigo(tablet, marta, "0000")
        assert "Código errado" in resp.content.decode()
        assert "token" not in resp.context

    def test_bloqueio_ao_fim_de_cinco_falhas(self, tablet, marta):
        for _ in range(5):
            escrever_codigo(tablet, marta, "0000")
        resp = escrever_codigo(tablet, marta)
        assert "Demasiadas tentativas" in resp.content.decode()

    def test_codigo_certo_mostra_so_as_acoes_do_estado(self, tablet, marta):
        corpo = escrever_codigo(tablet, marta).content.decode()
        assert "Fora de turno" in corpo
        assert 'value="entrada"' in corpo and 'value="saida"' not in corpo

        picar(tablet, marta, "entrada")
        corpo = escrever_codigo(tablet, marta).content.decode()
        assert "Em turno desde" in corpo
        assert 'value="saida"' in corpo and 'value="entrada"' not in corpo
        assert "Pausa · Refeição" in corpo and "Pausa · Pausa curta" in corpo


class TestQuiosqueMarcacao:
    def test_entrada_fica_com_origem_e_area_do_tablet(self, client, manager, restaurant, marta):
        cozinha = WorkArea.objects.get(restaurant=restaurant, name="Cozinha")
        ativar_tablet(client, manager, area=cozinha)
        picar(client, marta, "entrada")
        entry = TimeEntry.objects.get(worker=marta)
        assert entry.source == TimeEntry.Source.QUIOSQUE
        assert entry.work_area == cozinha

    def test_kiosk_code_never_opens_a_session(self, tablet, restaurant, manager):
        """Secção 7: depois de picar com código, quem está no tablet
        continua anónimo, mesmo que o titular seja gerente."""
        gerente = Worker.objects.create(restaurant=restaurant, full_name="Gerente Chefe", user=manager)
        gerente.set_kiosk_code("1357")
        resp = picar(tablet, gerente, "entrada", codigo="1357")
        assert "Entrada às" in resp.content.decode()
        assert gerente.open_entry is not None
        assert "_auth_user_id" not in tablet.session
        for url in [reverse("dashboard:home"), reverse("staff:home")]:
            resp = tablet.get(url)
            assert resp.status_code == 302 and reverse("accounts:login") in resp.url

    def test_next_person_does_not_inherit_previous(self, tablet, marta, rui):
        resp = escrever_codigo(tablet, marta)
        token_da_marta = resp.context["token"]
        tablet.post(reverse("kiosk:marcar", args=[marta.pk]), {"token": token_da_marta, "acao": "entrada"})
        # O seguinte não consegue picar em nome dele com o token da Marta,
        # nem com o token da Marta noutra pessoa.
        resp = tablet.post(reverse("kiosk:marcar", args=[rui.pk]), {"token": token_da_marta, "acao": "entrada"})
        assert "Não registado" in resp.content.decode()
        assert rui.open_entry is None
        # Com o próprio código, pica normalmente.
        picar(tablet, rui, "entrada", codigo="1122")
        assert rui.open_entry is not None

    def test_action_token_expires(self, tablet, marta, monkeypatch):
        token = escrever_codigo(tablet, marta).context["token"]
        monkeypatch.setattr(kiosk_views, "TOKEN_MAX_AGE", -1)
        resp = tablet.post(reverse("kiosk:marcar", args=[marta.pk]), {"token": token, "acao": "entrada"})
        assert "O tempo para picar acabou" in resp.content.decode()
        assert not TimeEntry.objects.exists()

    def test_token_forjado_recusado(self, tablet, marta):
        resp = tablet.post(reverse("kiosk:marcar", args=[marta.pk]), {"token": "falso", "acao": "entrada"})
        assert "Não registado" in resp.content.decode()
        assert not TimeEntry.objects.exists()

    def test_token_so_vale_uma_vez(self, tablet, marta):
        token = escrever_codigo(tablet, marta).context["token"]
        url = reverse("kiosk:marcar", args=[marta.pk])
        tablet.post(url, {"token": token, "acao": "entrada"})
        resp = tablet.post(url, {"token": token, "acao": "saida"})
        assert "já foi feita" in resp.content.decode()
        assert marta.open_entry is not None

    def test_pausa_e_fim_de_pausa(self, tablet, restaurant, marta):
        from attendance.models import Break, BreakType

        refeicao = BreakType.objects.get(restaurant=restaurant, name="Refeição")
        picar(tablet, marta, "entrada")
        resp = picar(tablet, marta, "pausa", tipo_pausa=refeicao.pk)
        assert "Início de pausa · Refeição às" in resp.content.decode()
        corpo = escrever_codigo(tablet, marta).content.decode()
        assert 'value="fim_pausa"' in corpo and 'value="saida"' not in corpo
        picar(tablet, marta, "fim_pausa")
        assert Break.objects.get().end is not None

    def test_pausa_de_outro_restaurante_recusada(self, tablet, marta):
        from attendance.models import Break, BreakType

        outra = Restaurant.objects.create(name="Outra Casa", slug="outra-casa")
        alheio = BreakType.objects.filter(restaurant=outra).first()
        picar(tablet, marta, "entrada")
        resp = picar(tablet, marta, "pausa", tipo_pausa=alheio.pk)
        assert "Escolha o tipo de pausa" in resp.content.decode()
        assert not Break.objects.exists()

    def test_erro_do_servico_aparece_como_nao_registado(self, tablet, marta):
        resp = picar(tablet, marta, "saida")
        corpo = resp.content.decode()
        assert "Não registado" in corpo and "não tem turno aberto" in corpo


class TestQuiosqueConfirmacao:
    def test_entry_confirmation_shows_planned_exit_and_forgotten_exit(self, tablet, marta):
        # 30 horas: o dia de trabalho é sempre o anterior, e o turno de hoje não lhe estende o limite.
        antiga = open_shift(worker=marta, at=timezone.now() - 30 * H)
        turno = _turno_publicado(marta, timezone.now())
        resp = picar(tablet, marta, "entrada")
        corpo = resp.content.decode()
        assert f"Saída prevista às {timezone.localtime(turno.end_at):%H:%M}" in corpo
        assert "A saída anterior ficou por picar" in corpo
        assert f"{timezone.localtime(antiga.check_in):%d/%m às %H:%M}" in corpo
        assert "Peça a correção na app" in corpo
        assert resp.context["espera"] == kiosk_views.ESPERA_ENTRADA == 15

    def test_entrada_sem_turno_previsto(self, tablet, marta):
        corpo = picar(tablet, marta, "entrada").content.decode()
        assert "Sem turno previsto hoje" in corpo
        assert "por picar" not in corpo and "por resolver" not in corpo

    def test_entrada_conta_os_registos_por_resolver(self, tablet, marta):
        esquecida = open_shift(worker=marta, at=timezone.now() - 30 * H)
        esquecida.missing_exit = True
        esquecida.save()
        corpo = picar(tablet, marta, "entrada").content.decode()
        assert "Tem <span" in corpo and "1</span> registo por resolver" in corpo
        assert "A saída anterior" not in corpo

    def test_quem_nao_tem_app_fala_com_o_gerente(self, tablet, rui):
        open_shift(worker=rui, at=timezone.now() - 30 * H)
        corpo = picar(tablet, rui, "entrada", codigo="1122").content.decode()
        assert "Fale com o gerente" in corpo and "na app" not in corpo

    def test_saida_tem_confirmacao_minima(self, tablet, marta):
        _turno_publicado(marta, timezone.now())
        picar(tablet, marta, "entrada")
        resp = picar(tablet, marta, "saida")
        corpo = resp.content.decode()
        assert "Saída às" in corpo
        assert "Saída prevista" not in corpo
        assert resp.context["espera"] == kiosk_views.ESPERA_CURTA == 5

    def test_aviso_de_saida_esquecida_no_ecra_de_acoes(self, tablet, marta):
        open_shift(worker=marta, at=timezone.now() - 11 * H)
        corpo = escrever_codigo(tablet, marta).content.decode()
        assert "Já passou da hora prevista de saída" in corpo

    def test_turno_em_curso_sem_aviso(self, tablet, marta):
        _turno_publicado(marta, timezone.now() - 2 * H, horas=8)
        open_shift(worker=marta, at=timezone.now() - 2 * H)
        corpo = escrever_codigo(tablet, marta).content.decode()
        assert "Já passou da hora prevista" not in corpo



class TestSaidaTardia:
    """R-012, decidido a 2026-10-27: com turno publicado, o quiosque pergunta
    se a pessoa saiu agora ou à hora prevista. A prevista vai ao gerente
    como pedido de correção; a saída pica-se à hora em que acontece."""

    def _atrasada(self, marta, horas_depois):
        """Turno de 4 h que acabou há `horas_depois` horas, com a entrada
        picada à hora e a saída por picar."""
        inicio = timezone.now() - (4 + horas_depois) * H
        turno = _turno_publicado(marta, inicio)
        return open_shift(worker=marta, at=inicio), turno

    def test_pergunta_com_turno(self, tablet, marta):
        _, turno = self._atrasada(marta, 1)
        corpo = escrever_codigo(tablet, marta).content.decode()
        assert "Já passou da hora prevista de saída" in corpo
        assert "Saí agora" in corpo
        assert f"Saí às <span class=\"font-dados\">{timezone.localtime(turno.end_at):%H:%M}</span>" in corpo

    def test_sem_turno_so_o_aviso(self, tablet, marta):
        open_shift(worker=marta, at=timezone.now() - 11 * H)
        corpo = escrever_codigo(tablet, marta).content.decode()
        assert "Já passou da hora prevista de saída" in corpo and "Saí às" not in corpo
        resp = picar(tablet, marta, "saida_prevista")
        assert "Não há turno previsto" in resp.content.decode()
        assert TimeEntry.objects.get().check_out is None

    def test_hora_prevista_pica_agora_e_pede_ao_gerente(self, tablet, marta, manager):
        entry, turno = self._atrasada(marta, 1)
        resp = picar(tablet, marta, "saida_prevista")
        corpo = resp.content.decode()
        assert "Pedido enviado ao gerente" in corpo and "fica a hora a que picou agora" in corpo
        entry.refresh_from_db()
        assert entry.check_out is not None and entry.check_out > turno.end_at
        pedido = CorrectionRequest.objects.get()
        assert pedido.status == CorrectionRequest.Status.PENDENTE
        assert (pedido.entry, pedido.new_check_in, pedido.new_check_out) == (entry, entry.check_in, turno.end_at)
        assert pedido.note == kiosk_views.MOTIVO_SAIDA_PREVISTA
        # O gerente aprova e o registo fica com a hora prevista.
        decide_correction(request_obj=pedido, user=manager, approve=True)
        entry.refresh_from_db()
        assert entry.check_out == turno.end_at

    def test_registo_por_resolver_nao_pergunta(self, tablet, marta):
        # Passado o limite, o registo já não é o turno em curso: o ecrã
        # oferece a entrada e a confirmação manda pedir a correção.
        self._atrasada(marta, 6)
        corpo = escrever_codigo(tablet, marta).content.decode()
        assert "Saí às" not in corpo and 'value="entrada"' in corpo

    def test_com_pedido_pendente_nao_pica_nada(self, tablet, marta):
        self._atrasada(marta, 1)
        picar(tablet, marta, "saida_prevista")
        entry = TimeEntry.objects.get()
        entry.check_out = None
        entry.save(update_fields=["check_out"])
        resp = picar(tablet, marta, "saida_prevista")
        assert "Já há um pedido pendente" in resp.content.decode()
        entry.refresh_from_db()
        assert entry.check_out is None and CorrectionRequest.objects.count() == 1


class TestAppColaborador:
    def test_home_sem_ficha(self, client, staff_user):
        client.force_login(staff_user)
        resp = client.get(reverse("staff:home"))
        assert resp.status_code == 200
        assert "Falta a ficha de trabalhador" in resp.content.decode()

    def test_sem_ficha_com_backoffice_tem_caminho_para_a_gestao(self, client, manager):
        client.force_login(manager)
        html = client.get(reverse("staff:home")).content.decode()
        assert f'href="{reverse("accounts:pos_login")}"' in html
        assert "Ir para a gestão" in html
        # O botão Sair é um formulário que faz POST ao logout.
        assert f'action="{reverse("accounts:logout")}"' in html and "Sair</button>" in html

    def test_inicio_com_ficha_e_backoffice_tem_a_gestao(self, client, manager, restaurant):
        Worker.objects.create(restaurant=restaurant, full_name="Gerente Teste", user=manager)
        client.force_login(manager)
        html = client.get(reverse("staff:home")).content.decode()
        assert f'href="{reverse("accounts:pos_login")}"' in html
        assert ">Gestão<" in html

    def test_colaborador_sem_backoffice_nao_ve_a_gestao(self, client, marta, staff_user):
        client.force_login(staff_user)
        for url in [reverse("staff:home"), reverse("staff:historico")]:
            html = client.get(url).content.decode()
            assert f'href="{reverse("accounts:pos_login")}"' not in html
            assert ">Gestão<" not in html and ">Ir para a gestão<" not in html

    def test_cabecalho_da_app_liga_a_gestao_ao_backoffice(self, client, manager, restaurant):
        Worker.objects.create(restaurant=restaurant, full_name="Gerente Teste", user=manager)
        client.force_login(manager)
        html = client.get(reverse("staff:historico")).content.decode()
        assert f'href="{reverse("accounts:pos_login")}"' in html
        assert ">Gestão<" in html

    @pytest.mark.parametrize("com_ficha,pagina", [(False, "staff:home"), (True, "staff:home"), (True, "staff:historico")])
    def test_gestao_abre_quando_a_casa_ativa_e_de_colaborador(self, client, restaurant, staff_user, com_ficha, pagina):
        """Colaborador na casa ativa e gerente noutra: a ligação para a gestão
        leva à casa onde tem backoffice, não a um 403."""
        outra = Restaurant.objects.create(organization=restaurant.organization, name="Tasca Dois", slug="tasca-dois")
        dar_acesso(staff_user, outra, User.Role.MANAGER)
        if com_ficha:
            Worker.objects.create(restaurant=restaurant, full_name="Marta Silva", user=staff_user)
        client.force_login(staff_user)
        sessao = client.session
        sessao[SESSION_KEY] = restaurant.pk
        sessao.save()
        html = client.get(reverse(pagina)).content.decode()
        href = re.search(r'<a href="([^"]+)"[^>]*>(?:Gestão|Ir para a gestão)<', html).group(1)
        resp = client.get(href, follow=True)
        assert resp.status_code == 200 and resp.redirect_chain[-1][0] == reverse("dashboard:home")

    def test_gestao_tem_a_minha_app_no_menu_da_conta(self, client, manager):
        client.force_login(manager)
        html = client.get(reverse("dashboard:home")).content.decode()
        assert f'href="{reverse("staff:home")}"' in html
        assert "A minha app" in html

    def test_so_o_superutilizador_ve_o_admin_no_menu_da_conta(self, client, admin_user, restaurant):
        """O admin do Django não separa grupos: a ligação é só da equipa Opero."""
        dono = User.objects.create_user(
            email="dono@tasca.pt", password="segredo-de-teste-123", organization=restaurant.organization,
            is_group_admin=True,
        )
        for conta in (admin_user, dono):
            client.force_login(conta)
            html = client.get(reverse("dashboard:home")).content.decode()
            assert f'href="{reverse("admin:index")}"' not in html
        admin_user.is_staff = admin_user.is_superuser = True
        admin_user.save()
        client.force_login(admin_user)
        html = client.get(reverse("dashboard:home")).content.decode()
        assert f'href="{reverse("admin:index")}"' in html
        assert "Admin da plataforma" in html

    def test_staff_app_has_no_mark_button(self, client, marta, staff_user):
        client.force_login(staff_user)
        corpo = client.get(reverse("staff:home")).content.decode()
        assert 'name="acao"' not in corpo
        assert "O ponto pica-se no tablet" in corpo
        with pytest.raises(NoReverseMatch):
            reverse("staff:marcar")
        assert client.post("/equipa/marcar/", {"acao": "entrada"}).status_code == 404
        assert not TimeEntry.objects.exists()

    def test_home_mostra_o_estado_e_o_turno_de_hoje(self, client, marta, staff_user):
        turno = _turno_publicado(marta, timezone.now())
        open_shift(worker=marta, at=timezone.now())
        client.force_login(staff_user)
        corpo = client.get(reverse("staff:home")).content.decode()
        assert "Em turno" in corpo
        assert f"{timezone.localtime(turno.start_at):%H:%M}" in corpo

    def test_home_sem_turno_publicado(self, client, marta, staff_user):
        client.force_login(staff_user)
        corpo = client.get(reverse("staff:home")).content.decode()
        assert "Fora de turno" in corpo and "Sem turno publicado para hoje" in corpo

    def test_totais_do_dia(self, client, marta, staff_user):
        open_shift(worker=marta, at=timezone.now() - datetime.timedelta(hours=3, minutes=10))
        client.force_login(staff_user)
        corpo = client.get(reverse("staff:home")).content.decode()
        assert "3h1" in corpo  # 3h10 ou 3h11 conforme o segundo

    def test_equipa_sem_sessao_vai_para_o_login(self, client):
        for nome in ["staff:home", "staff:historico", "staff:ferias", "staff:turnos"]:
            resp = client.get(reverse(nome))
            assert resp.status_code == 302
            assert reverse("accounts:login") in resp.url, nome

    def test_pin_login_ja_nao_existe(self, client):
        assert client.get("/equipa/entrar/").status_code == 404


class TestHistoricoEFerias:
    def test_historico_proprio(self, client, marta, staff_user):
        open_shift(worker=marta)
        client.force_login(staff_user)
        corpo = client.get(reverse("staff:historico")).content.decode()
        assert "em turno" in corpo

    def test_pedido_de_ferias_em_tres_campos(self, client, marta, staff_user):
        client.force_login(staff_user)
        resp = client.post(
            reverse("staff:ferias"),
            {"start_date": "2026-10-01", "end_date": "2026-10-07", "request_note": "casamento"},
        )
        assert resp.status_code == 302
        pedido = VacationRequest.objects.get()
        assert pedido.worker == marta
        assert pedido.status == VacationRequest.Status.PENDENTE

    def test_lista_so_mostra_os_proprios_pedidos(self, client, restaurant, marta, staff_user):
        outro = Worker.objects.create(restaurant=restaurant, full_name="Rui Gomes")
        VacationRequest.objects.create(
            worker=outro,
            start_date=datetime.date(2026, 10, 1),
            end_date=datetime.date(2026, 10, 7),
            request_note="segredo do rui",
        )
        client.force_login(staff_user)
        corpo = client.get(reverse("staff:ferias")).content.decode()
        assert "segredo do rui" not in corpo


class TestPWA:
    def test_sw_servido_na_raiz(self, client):
        resp = client.get("/sw.js")
        assert resp.status_code == 200
        assert "javascript" in resp["Content-Type"]
        assert "opero-shell" in resp.content.decode()

    def test_manifest_disponivel(self, client, settings):
        import pathlib

        manifest = pathlib.Path(settings.BASE_DIR) / "static" / "manifest.webmanifest"
        assert manifest.exists()
        conteudo = manifest.read_text(encoding="utf-8")
        assert '"start_url": "/equipa/"' in conteudo

    def test_app_js_sem_fila_offline(self, settings):
        import pathlib

        conteudo = (pathlib.Path(settings.BASE_DIR) / "static" / "js" / "app.js").read_text(encoding="utf-8")
        assert "serviceWorker" in conteudo
        assert "localStorage" not in conteudo and "marcado_em" not in conteudo


class TestDashboard:
    def test_dashboard_mostra_os_quatro_sinais(self, client, restaurant, manager):
        import datetime as dt

        from attendance.services import open_shift as abrir
        from inventory.models import Category, Item

        cat = Category.objects.create(restaurant=restaurant, name="Cat dash")
        Item.objects.create(restaurant=restaurant, name="Artigo vazio", category=cat, minimum_stock=1)
        w = Worker.objects.create(restaurant=restaurant, full_name="Bea Nunes")
        abrir(worker=w, at=timezone.now() - dt.timedelta(hours=2))
        VacationRequest.objects.create(
            worker=w,
            start_date=dt.date.today() + dt.timedelta(days=10),
            end_date=dt.date.today() + dt.timedelta(days=12),
        )
        client.force_login(manager)
        corpo = client.get(reverse("dashboard:home")).content.decode()
        assert "Artigo vazio" in corpo
        # O pedido pendente vai para «Por tratar», não para o cartão «Ausentes hoje».
        assert "pedido de férias por decidir" in corpo
        assert "Ninguém está ausente hoje." in corpo
        assert "Em turno agora" in corpo

    def test_dashboard_do_resp_stock_sem_areas_de_pessoas(self, client, restaurant, stock_user):
        client.force_login(stock_user)
        corpo = client.get(reverse("dashboard:home")).content.decode()
        assert "Stock abaixo" in corpo
        assert "Em turno agora" not in corpo

    def test_comando_demo_e_idempotente(self, db):
        from django.core.management import call_command

        call_command("demo", verbosity=0, forcar=True)
        call_command("demo", verbosity=0, forcar=True)
        from core.models import Restaurant

        assert Restaurant.objects.filter(slug="tasca-da-esquina").count() == 1
        assert Worker.objects.filter(full_name="Marta Silva").count() == 1
        gustavo = Worker.objects.get(full_name="Gustavo Reis")
        assert gustavo.user.role == gustavo.user.Role.MANAGER
        assert gustavo.check_kiosk_code("1357")


def test_app_le_as_casas_da_conta_uma_vez_por_pagina(client, manager, monkeypatch):
    """O middleware ja leu as casas; a ligacao «Gestao» nao as volta a pedir."""
    chamadas = []
    original = User.casas
    monkeypatch.setattr(User, "casas", lambda self: chamadas.append(1) or original(self))
    client.force_login(manager)
    assert client.get(reverse("staff:home")).status_code == 200
    assert len(chamadas) == 1

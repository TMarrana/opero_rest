"""Editar um turno no planeador: mudar as horas e a área de um turno que
já existe. Um turno publicado volta a rascunho e conta como «alterado» na
publicação seguinte; o turno guardado de origem e o nome ficam."""
import datetime

import pytest
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from core.middleware import SESSION_KEY
from core.models import Restaurant, WorkArea
from shifts import services
from shifts.models import Shift, ShiftTemplate
from workers.models import Worker

pytestmark = pytest.mark.django_db
User = get_user_model()

T = datetime.time
DIA = datetime.timedelta(days=1)


@pytest.fixture
def worker(restaurant, staff_user):
    return Worker.objects.create(restaurant=restaurant, full_name="Marta Silva", user=staff_user)


@pytest.fixture
def sala(restaurant):
    return WorkArea.objects.get(restaurant=restaurant, name="Sala")


@pytest.fixture
def cozinha(restaurant):
    return WorkArea.objects.get(restaurant=restaurant, name="Cozinha")


@pytest.fixture
def almoco(restaurant, sala):
    return ShiftTemplate.objects.create(restaurant=restaurant, name="Almoço", start=T(12), end=T(15), work_area=sala)


@pytest.fixture
def proxima():
    """Segunda-feira da próxima semana."""
    return services.week_start(timezone.localdate()) + 7 * DIA


def _hora(dt):
    return timezone.localtime(dt).time()


def _celula(worker, dia):
    return reverse("shifts:celula", args=[worker.pk, dia.isoformat()])


def _editar(client, shift, start, end, work_area=""):
    return client.post(
        _celula(shift.worker, shift.work_date),
        {"acao": "editar", "turno": shift.pk, "start": start, "end": end, "work_area": work_area},
    )


def _mensagens(resposta):
    return [str(m) for m in get_messages(resposta.wsgi_request)]


class TestServico:
    def test_rascunho_fica_rascunho_com_horas_novas(self, restaurant, worker, proxima):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, start=T(9), end=T(13))
        services.update_shift(shift=s, start=T(10), end=T(14))
        s.refresh_from_db()
        assert s.state == Shift.State.RASCUNHO and not s.was_published
        assert (_hora(s.start_at), _hora(s.end_at)) == (T(10), T(14))
        assert s.work_date == proxima

    def test_publicado_volta_a_rascunho_e_conta_como_alterado(self, restaurant, worker, almoco, proxima, manager):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        services.publish_week(restaurant=restaurant, week=proxima, user=manager)
        s.refresh_from_db()
        services.update_shift(shift=s, start=T(13), end=T(16))
        s.refresh_from_db()
        assert s.state == Shift.State.RASCUNHO and s.was_published
        mud = services.changes(restaurant, proxima)
        assert mud["alterados"] == [s] and mud["novos"] == []
        pub = services.publish_week(restaurant=restaurant, week=proxima, user=manager)
        assert "1 alterado" in pub.summary and "0 novo" in pub.summary

    def test_area_fica_quando_nao_se_indica(self, restaurant, worker, almoco, sala, proxima):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        services.update_shift(shift=s, start=T(13), end=T(16))
        s.refresh_from_db()
        assert s.work_area == sala

    def test_area_muda_ou_sai_quando_se_indica(self, restaurant, worker, almoco, cozinha, proxima):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        services.update_shift(shift=s, start=T(12), end=T(15), work_area=cozinha)
        s.refresh_from_db()
        assert s.work_area == cozinha
        services.update_shift(shift=s, start=T(12), end=T(15), work_area=None)
        s.refresh_from_db()
        assert s.work_area is None

    def test_guarda_o_turno_guardado_e_o_nome(self, restaurant, worker, almoco, proxima):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        services.update_shift(shift=s, start=T(11), end=T(17))
        s.refresh_from_db()
        assert s.template == almoco and s.label == "Almoço"
        assert s.duration == datetime.timedelta(hours=6)

    def test_fim_antes_do_inicio_acaba_no_dia_seguinte(self, restaurant, worker, proxima):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, start=T(18), end=T(23))
        services.update_shift(shift=s, start=T(20), end=T(2))
        s.refresh_from_db()
        assert s.work_date == proxima
        assert timezone.localtime(s.end_at).date() == proxima + DIA
        assert s.duration == datetime.timedelta(hours=6)

    def test_inicio_igual_ao_fim_recusado(self, restaurant, worker, proxima):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, start=T(9), end=T(13))
        with pytest.raises(ValidationError, match="não podem ser iguais"):
            services.update_shift(shift=s, start=T(10), end=T(10))
        s.refresh_from_db()
        assert (_hora(s.start_at), _hora(s.end_at)) == (T(9), T(13))

    def test_turno_a_remover_nao_se_edita(self, restaurant, worker, almoco, proxima, manager):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        services.publish_week(restaurant=restaurant, week=proxima, user=manager)
        s.refresh_from_db()
        services.remove_shift(shift=s)
        with pytest.raises(ValidationError, match="remoção"):
            services.update_shift(shift=s, start=T(13), end=T(16))
        s.refresh_from_db()
        assert (_hora(s.start_at), _hora(s.end_at)) == (T(12), T(15)) and s.pending_removal

    def test_sem_alteracoes_publicado_fica_publicado(self, restaurant, worker, almoco, sala, proxima, manager):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        services.publish_week(restaurant=restaurant, week=proxima, user=manager)
        s.refresh_from_db()
        antes = s.updated_at
        assert services.update_shift(shift=s, start=T(12), end=T(15), work_area=sala) is False
        assert services.update_shift(shift=s, start=T(12), end=T(15)) is False
        s.refresh_from_db()
        assert s.state == Shift.State.PUBLICADO and s.updated_at == antes
        assert services.changes(restaurant, proxima)["alterados"] == []

    def test_so_a_area_tambem_e_alteracao(self, restaurant, worker, almoco, proxima, manager):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        services.publish_week(restaurant=restaurant, week=proxima, user=manager)
        s.refresh_from_db()
        assert services.update_shift(shift=s, start=T(12), end=T(15), work_area=None) is True
        s.refresh_from_db()
        assert s.state == Shift.State.RASCUNHO and s.work_area is None
        assert services.changes(restaurant, proxima)["alterados"] == [s]

    def test_turno_em_reserva_nao_se_edita(self, restaurant, worker, almoco, proxima):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        s.state = Shift.State.RESERVA
        s.save()
        with pytest.raises(ValidationError, match="cancele a ausência ou apague o turno"):
            services.update_shift(shift=s, start=T(13), end=T(16))
        s.refresh_from_db()
        assert s.state == Shift.State.RESERVA and _hora(s.start_at) == T(12)


class TestLoteDepoisDeEditar:
    def test_lote_nao_duplica_turno_guardado_com_horas_mudadas(self, restaurant, worker, almoco, proxima):
        """Um «Almoço» passado para as 13:00 continua a ser o «Almoço» desse
        dia: aplicar «Almoço» em lote não cria outro às 12:00."""
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        services.update_shift(shift=s, start=T(13), end=T(17))
        criados = services.bulk_create(restaurant=restaurant, template=almoco, workers=[worker], days=[proxima])
        assert criados == 0
        assert Shift.objects.filter(worker=worker).count() == 1

    def test_lote_cria_nos_outros_dias(self, restaurant, worker, almoco, proxima):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        services.update_shift(shift=s, start=T(13), end=T(17))
        criados = services.bulk_create(
            restaurant=restaurant, template=almoco, workers=[worker], days=[proxima, proxima + DIA]
        )
        assert criados == 1


class TestVista:
    def test_guardar_sem_mexer_da_mensagem_neutra(self, client, restaurant, worker, almoco, sala, proxima, manager):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        services.publish_week(restaurant=restaurant, week=proxima, user=manager)
        client.force_login(manager)
        mensagens = _mensagens(_editar(client, s, "12:00", "15:00", sala.pk))
        assert "Nada mudou" in mensagens and "Turno alterado" not in mensagens
        s.refresh_from_db()
        assert s.state == Shift.State.PUBLICADO

    def test_turno_em_reserva_mostra_o_erro(self, client, restaurant, worker, almoco, proxima, manager):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        s.state = Shift.State.RESERVA
        s.save()
        client.force_login(manager)
        assert any("ausência" in m for m in _mensagens(_editar(client, s, "13:00", "16:00")))
        s.refresh_from_db()
        assert _hora(s.start_at) == T(12)

    def test_editar_no_painel(self, client, restaurant, worker, almoco, cozinha, proxima, manager):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        client.force_login(manager)
        resposta = _editar(client, s, "13:00", "17:30", cozinha.pk)
        assert resposta.status_code == 302
        assert resposta["Location"].endswith(f"?semana={proxima.isoformat()}")
        assert "Turno alterado" in _mensagens(resposta)
        s.refresh_from_db()
        assert (_hora(s.start_at), _hora(s.end_at)) == (T(13), T(17, 30))
        assert s.work_area == cozinha and s.label == "Almoço"

    def test_sem_area_tira_a_area(self, client, restaurant, worker, almoco, proxima, manager):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        client.force_login(manager)
        _editar(client, s, "12:00", "15:00", "")
        s.refresh_from_db()
        assert s.work_area is None

    def test_area_arquivada_fica_se_nao_se_mexe(self, client, restaurant, worker, almoco, sala, proxima, manager):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        sala.archived_at = timezone.now()
        sala.save()
        client.force_login(manager)
        resposta = _editar(client, s, "13:00", "16:00", sala.pk)
        assert "Turno alterado" in _mensagens(resposta)
        s.refresh_from_db()
        assert s.work_area == sala and _hora(s.start_at) == T(13)

    def test_inicio_igual_ao_fim_mostra_o_erro(self, client, restaurant, worker, proxima, manager):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, start=T(9), end=T(13))
        client.force_login(manager)
        resposta = _editar(client, s, "10:00", "10:00")
        assert "O início e o fim do turno não podem ser iguais." in _mensagens(resposta)
        s.refresh_from_db()
        assert _hora(s.start_at) == T(9)

    @pytest.mark.parametrize("start, end", [("25:00", "13:00"), ("", "13:00"), ("09:00", "")])
    def test_horas_invalidas_mostram_o_erro(self, client, restaurant, worker, proxima, manager, start, end):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, start=T(9), end=T(13))
        client.force_login(manager)
        resposta = _editar(client, s, start, end)
        assert resposta.status_code == 302
        assert "Verifique os campos do turno." in _mensagens(resposta)
        s.refresh_from_db()
        assert (_hora(s.start_at), _hora(s.end_at)) == (T(9), T(13))

    def test_turno_a_remover_mostra_o_erro(self, client, restaurant, worker, almoco, proxima, manager):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        services.publish_week(restaurant=restaurant, week=proxima, user=manager)
        s.refresh_from_db()
        services.remove_shift(shift=s)
        client.force_login(manager)
        resposta = _editar(client, s, "13:00", "16:00")
        assert any("remoção" in m for m in _mensagens(resposta))
        s.refresh_from_db()
        assert _hora(s.start_at) == T(12)

    @pytest.mark.parametrize("turno", ["", "abc"])
    def test_id_de_turno_estragado_da_404(self, client, worker, proxima, manager, turno):
        client.force_login(manager)
        resposta = client.post(
            _celula(worker, proxima), {"acao": "editar", "turno": turno, "start": "10:00", "end": "14:00"}
        )
        assert resposta.status_code == 404

    def test_colaborador_nao_edita(self, client, restaurant, worker, proxima, staff_user):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, start=T(9), end=T(13))
        client.force_login(staff_user)
        assert _editar(client, s, "10:00", "14:00").status_code == 403
        s.refresh_from_db()
        assert _hora(s.start_at) == T(9)


@pytest.fixture
def casa_b(restaurant):
    return Restaurant.objects.create(organization=restaurant.organization, name="Tasca da Baixa", slug="tasca-da-baixa")


def _na_casa(client, user, casa):
    client.force_login(user)
    sessao = client.session
    sessao[SESSION_KEY] = casa.pk
    sessao.save()


def test_turno_de_outra_casa_da_404(client, restaurant, casa_b, worker, proxima, manager):
    """A Marta também trabalha na Baixa: o turno de lá aparece no painel de
    cá, mas só se muda no planeador dessa casa."""
    worker.other_restaurants.add(casa_b)
    de_b = services.create_shift(restaurant=casa_b, worker=worker, day=proxima, start=T(9), end=T(13))
    _na_casa(client, manager, restaurant)
    assert _editar(client, de_b, "10:00", "14:00").status_code == 404
    de_b.refresh_from_db()
    assert _hora(de_b.start_at) == T(9)


class TestPainel:
    def test_lapis_e_formulario_preenchido(self, client, restaurant, worker, almoco, sala, proxima, manager):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        client.force_login(manager)
        html = client.get(_celula(worker, proxima)).content.decode()
        assert 'aria-label="Editar turno das 12:00"' in html
        assert 'name="acao" value="editar"' in html
        assert f'name="turno" value="{s.pk}"' in html
        assert f'id="id_editar_{s.pk}_start"' in html and 'value="12:00"' in html
        assert f'id="id_editar_{s.pk}_end"' in html and 'value="15:00"' in html
        assert f'<option value="{sala.pk}" selected>' in html

    def test_sem_lapis_no_turno_a_remover(self, client, restaurant, worker, almoco, proxima, manager):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        services.publish_week(restaurant=restaurant, week=proxima, user=manager)
        s.refresh_from_db()
        services.remove_shift(shift=s)
        client.force_login(manager)
        html = client.get(_celula(worker, proxima)).content.decode()
        assert "a remover na publicação" in html
        assert "Editar turno" not in html and 'value="editar"' not in html

    def test_sem_lapis_no_turno_em_reserva(self, client, restaurant, worker, almoco, proxima, manager):
        s = services.create_shift(restaurant=restaurant, worker=worker, day=proxima, template=almoco)
        s.state = Shift.State.RESERVA
        s.save()
        client.force_login(manager)
        html = client.get(_celula(worker, proxima)).content.decode()
        assert "Reserva" in html and "Apagar turno" in html
        assert "Editar turno" not in html and 'value="editar"' not in html

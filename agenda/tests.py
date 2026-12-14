from datetime import date, datetime, time, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from contas.models import Profissional
from .models import Agendamento, Bloqueio, HorarioTrabalho, Servico
from .services import HorarioIndisponivel, criar_agendamento, horarios_livres


class DisponibilidadeTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="profissional@example.com",
            password="senha-segura-123",
        )
        self.profissional = Profissional.objects.create(
            user=user,
            nome_negocio="Estudio de Teste",
            slug="estudio-de-teste",
            whatsapp="11999999999",
            antecedencia_horas=0,
            dias_futuros_max=30,
            passo_minutos=30,
        )
        self.servico = Servico.objects.create(
            profissional=self.profissional,
            nome="Atendimento",
            preco="50.00",
            duracao_minutos=30,
        )
        self.dia = date(2030, 1, 7)
        self.agora = timezone.make_aware(
            datetime.combine(self.dia, time(8)),
            timezone.get_current_timezone(),
        )
        HorarioTrabalho.objects.create(
            profissional=self.profissional,
            dia_semana=self.dia.weekday(),
            inicio=time(9),
            fim=time(11),
        )
        self.now_patch = patch("agenda.services.timezone.now", return_value=self.agora)
        self.localdate_patch = patch(
            "agenda.services.timezone.localdate",
            return_value=self.dia,
        )
        self.now_patch.start()
        self.localdate_patch.start()
        self.addCleanup(self.now_patch.stop)
        self.addCleanup(self.localdate_patch.stop)

    def horario(self, hora, minuto=0):
        return timezone.make_aware(
            datetime.combine(self.dia, time(hora, minuto)),
            timezone.get_current_timezone(),
        )

    def test_lista_horarios_que_cabem_na_faixa_de_atendimento(self):
        self.assertEqual(
            horarios_livres(self.profissional, self.servico, self.dia),
            [
                self.horario(9),
                self.horario(9, 30),
                self.horario(10),
                self.horario(10, 30),
            ],
        )

    def test_remove_agendamentos_pendentes_e_bloqueios_sem_remover_horarios_adjacentes(self):
        Agendamento.objects.create(
            profissional=self.profissional,
            servico=self.servico,
            cliente_nome="Cliente",
            cliente_whatsapp="11988887777",
            inicio=self.horario(9, 30),
            fim=self.horario(10),
        )
        Bloqueio.objects.create(
            profissional=self.profissional,
            inicio=self.horario(10, 30),
            fim=self.horario(11),
        )

        self.assertEqual(
            horarios_livres(self.profissional, self.servico, self.dia),
            [self.horario(9), self.horario(10)],
        )

    def test_agendamento_recusado_nao_ocupa_o_horario(self):
        Agendamento.objects.create(
            profissional=self.profissional,
            servico=self.servico,
            cliente_nome="Cliente",
            cliente_whatsapp="11988887777",
            inicio=self.horario(9),
            fim=self.horario(9, 30),
            status=Agendamento.Status.RECUSADO,
        )

        self.assertEqual(len(horarios_livres(self.profissional, self.servico, self.dia)), 4)

    def test_nao_oferece_datas_alem_do_limite_configurado(self):
        dia_fora_do_limite = self.dia + timedelta(days=31)

        self.assertEqual(
            horarios_livres(self.profissional, self.servico, dia_fora_do_limite),
            [],
        )

    def test_revalida_horario_antes_de_criar_agendamento(self):
        Agendamento.objects.create(
            profissional=self.profissional,
            servico=self.servico,
            cliente_nome="Outra cliente",
            cliente_whatsapp="11988887777",
            inicio=self.horario(9),
            fim=self.horario(9, 30),
        )

        with self.assertRaises(HorarioIndisponivel):
            criar_agendamento(
                self.profissional,
                self.servico,
                self.horario(9),
                "Cliente",
                "11988886666",
            )

    def test_cria_agendamento_com_fim_calculado_e_status_pendente(self):
        agendamento = criar_agendamento(
            self.profissional,
            self.servico,
            self.horario(9),
            "Cliente",
            "11988886666",
        )

        self.assertEqual(agendamento.status, Agendamento.Status.PENDENTE)
        self.assertEqual(agendamento.fim, self.horario(9, 30))

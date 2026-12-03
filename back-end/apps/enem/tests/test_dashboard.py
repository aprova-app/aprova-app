from datetime import datetime, timedelta, timezone
import json

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from rest_framework.test import APIClient


class DashboardAPITest(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(
            email="painel@example.com", password="senha-teste-123", nome="Aluno",
        )
        self.outro = get_user_model().objects.create_user(
            email="outro-painel@example.com", password="senha-teste-456", nome="Outro",
        )
        self.client = APIClient()
        self.client.force_authenticate(self.usuario)
        self.data = datetime(2026, 1, 1, 15, tzinfo=timezone.utc)
        with connection.cursor() as cursor:
            cursor.execute("CREATE TABLE t_disciplina (cd_disciplina BIGINT PRIMARY KEY, ds_diciplina TEXT)")
            # IDs propositalmente diferentes da posição alfabética.
            cursor.execute("INSERT INTO t_disciplina VALUES (42, 'matematica'), (7, 'linguagens')")
            cursor.execute("CREATE TABLE t_questao (cd_questao BIGINT PRIMARY KEY, cd_disciplina BIGINT)")
            cursor.execute("INSERT INTO t_questao VALUES (100, 42), (200, 7)")

    def tearDown(self):
        with connection.cursor() as cursor:
            cursor.execute("DROP TABLE t_questao, t_disciplina")

    def criar_prova(self, acertos, erros, *, usuario=None, concluida=True, anterior=None, ativa=True):
        usuario = usuario or self.usuario
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO t_simulado (id_usuario, js_parametros, st_ativo) VALUES (%s, %s::jsonb, %s) RETURNING cd_simulado",
                [usuario.id, json.dumps({"retake_of": anterior} if anterior else {}), ativa],
            )
            id = cursor.fetchone()[0]
            if concluida:
                total = acertos + erros
                cursor.execute(
                    """INSERT INTO t_resultado_simulado (
                        cd_usuario, cd_simulado, nr_questoes, nr_respondidas,
                        nr_acertos, nr_erros, vl_percentual, nr_pontos, dt_finalizacao
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, 0, %s)""",
                    [usuario.id, id, total, total, acertos, erros, round(100 * acertos / total, 2), self.data + timedelta(minutes=id)],
                )
        return id

    def responder(self, simulado, questao, correta, *, usuario=None):
        usuario = usuario or self.usuario
        with connection.cursor() as cursor:
            cursor.execute("SELECT count(*) + 1 FROM t_simulado_questao WHERE cd_simulado = %s", [simulado])
            ordem = cursor.fetchone()[0]
            cursor.execute("INSERT INTO t_simulado_questao (cd_simulado, cd_questao, nr_ordem) VALUES (%s, %s, %s)", [simulado, questao, ordem])
            cursor.execute(
                "INSERT INTO t_resposta (cd_usuario, cd_simulado, cd_questao, cd_alternativa, in_acertou) VALUES (%s, %s, %s, 1, %s)",
                [usuario.id, simulado, questao, correta],
            )

    def consultar(self):
        response = self.client.get('/api/v1/dashboard/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Cache-Control'], 'no-store')
        return response.data

    def test_exige_autenticacao(self):
        self.client.force_authenticate(user=None)
        response = self.client.get('/api/v1/dashboard/')
        self.assertIn(response.status_code, (401, 403))
        self.assertNotIn('completed_exams', response.data)

    def test_numeracao_individual_com_ids_globais_intercalados(self):
        primeira = self.criar_prova(1, 0)
        outra = self.criar_prova(1, 0, usuario=self.outro)
        segunda = self.criar_prova(1, 0)
        minhas = self.consultar()['recent_exams']
        self.assertEqual([(p['id'], p['number']) for p in minhas], [(segunda, 2), (primeira, 1)])
        self.client.force_authenticate(self.outro)
        self.assertEqual([(p['id'], p['number']) for p in self.consultar()['recent_exams']], [(outra, 1)])

    def test_numeracao_historico_considera_paginas_e_provas_inativas(self):
        original = self.criar_prova(1, 0, ativa=False)
        for _ in range(21):
            self.criar_prova(1, 0)
        nova = self.criar_prova(1, 0, anterior=original)
        primeira = self.client.get('/api/v1/mock-exams/history/').data
        segunda = self.client.get('/api/v1/mock-exams/history/?page=2').data
        self.assertEqual(primeira['results'][0]['id'], nova)
        self.assertEqual(primeira['results'][0]['number'], 23)
        self.assertEqual(primeira['results'][0]['retake_number'], 1)
        self.assertEqual([p['number'] for p in segunda['results']], [3, 2])
        self.assertEqual(self.consultar()['recent_exams'][0]['number'], 23)

    def test_identificacao_nao_expoe_simulado_de_outro_usuario(self):
        from apps.enem.services.numeracao import identificacao_simulado
        outra = self.criar_prova(1, 0, usuario=self.outro)
        self.assertEqual(identificacao_simulado(outra, self.usuario.id), {})

    def test_sem_historico_tem_totais_zero_e_listas_vazias(self):
        self.assertEqual(self.consultar(), {
            'completed_exams': 0, 'answered_questions': 0, 'correct_answers': 0,
            'incorrect_answers': 0, 'accuracy_percentage': 0,
            'subjects': [], 'recent_exams': [],
        })

    def test_soma_resultados_e_calcula_taxa_ponderada(self):
        self.criar_prova(7, 3)
        self.criar_prova(4, 1)
        self.criar_prova(1, 0, concluida=False)
        dados = self.consultar()
        self.assertEqual(dados['completed_exams'], 2)
        self.assertEqual(dados['correct_answers'], 11)
        self.assertEqual(dados['incorrect_answers'], 4)
        self.assertEqual(dados['answered_questions'], 15)
        self.assertEqual(dados['accuracy_percentage'], 73.33)

    def test_nao_inclui_respostas_em_andamento(self):
        simulado = self.criar_prova(1, 1, concluida=False)
        self.responder(simulado, 100, True)
        self.assertEqual(self.consultar()['subjects'], [])
        self.assertEqual(self.consultar()['correct_answers'], 0)

    def test_areas_isoladas_com_id_real_e_sem_multiplicar_totais(self):
        a = self.criar_prova(1, 1)
        self.responder(a, 100, True)
        self.responder(a, 200, False)
        b = self.criar_prova(1, 0)
        self.responder(b, 100, True)
        dados = self.consultar()
        self.assertEqual(dados['completed_exams'], 2)
        self.assertEqual(dados['answered_questions'], 3)
        self.assertEqual(dados['subjects'], [
            {'subject_id': 7, 'name': 'linguagens', 'answered_questions': 1,
             'correct_answers': 0, 'incorrect_answers': 1, 'accuracy_percentage': 0},
            {'subject_id': 42, 'name': 'matematica', 'answered_questions': 2,
             'correct_answers': 2, 'incorrect_answers': 0, 'accuracy_percentage': 100},
        ])

    def test_catalogo_sem_coluna_de_codigo_usa_mapeamento_existente(self):
        with connection.cursor() as cursor:
            cursor.execute('ALTER TABLE t_disciplina DROP COLUMN cd_disciplina')
            cursor.execute('UPDATE t_questao SET cd_disciplina = CASE WHEN cd_questao = 100 THEN 2 ELSE 1 END')
        simulado = self.criar_prova(1, 1)
        self.responder(simulado, 100, True)
        self.responder(simulado, 200, False)
        areas = self.consultar()['subjects']
        self.assertEqual([(a['name'], a['accuracy_percentage']) for a in areas], [('linguagens', 0), ('matematica', 100)])

    def test_isola_historico_e_ignora_usuario_informado_na_url(self):
        minha = self.criar_prova(4, 1)
        self.criar_prova(0, 10, usuario=self.outro)
        response = self.client.get(f'/api/v1/dashboard/?user_id={self.outro.id}')
        self.assertEqual(response.data['completed_exams'], 1)
        self.assertEqual(response.data['correct_answers'], 4)
        self.assertEqual([item['id'] for item in response.data['recent_exams']], [minha])
        self.client.force_authenticate(self.outro)
        self.assertEqual(self.consultar()['correct_answers'], 0)

    def test_resultado_com_dono_incompativel_nao_e_exposto(self):
        id = self.criar_prova(5, 0)
        with connection.cursor() as cursor:
            cursor.execute('UPDATE t_resultado_simulado SET cd_usuario = %s WHERE cd_simulado = %s', [self.outro.id, id])
        self.assertEqual(self.consultar()['completed_exams'], 0)
        self.client.force_authenticate(self.outro)
        self.assertEqual(self.consultar()['completed_exams'], 0)

    def test_atualiza_depois_da_finalizacao_e_preserva_nova_tentativa(self):
        original = self.criar_prova(6, 4)
        antes = self.consultar()
        novo = self.criar_prova(8, 2, anterior=original)
        depois = self.consultar()
        self.assertEqual(antes['completed_exams'], 1)
        self.assertEqual(depois['completed_exams'], 2)
        self.assertEqual([(p['id'], p['accuracy_percentage']) for p in depois['recent_exams']], [(novo, 80), (original, 60)])
        self.assertEqual(depois['recent_exams'][0]['retake_of'], original)
        self.client.force_authenticate(user=None)
        self.client.force_authenticate(self.usuario)
        self.assertEqual(self.consultar(), depois)

    def test_atividades_recentes_limitadas_sem_limitar_os_totais(self):
        ids = [self.criar_prova(1, 0) for _ in range(12)]
        dados = self.consultar()
        self.assertEqual(dados['completed_exams'], 12)
        self.assertEqual(dados['correct_answers'], 12)
        self.assertEqual([p['id'] for p in dados['recent_exams']], list(reversed(ids))[:10])

    def test_simulado_inativo_nao_e_contabilizado(self):
        self.criar_prova(10, 0, ativa=False)
        self.assertEqual(self.consultar()['completed_exams'], 0)

    def test_percentuais_por_area_correspondem_as_respostas(self):
        simulado = self.criar_prova(11, 4)
        with connection.cursor() as cursor:
            cursor.executemany('INSERT INTO t_questao VALUES (%s, %s)',
                               [(1000 + i, 42 if i < 10 else 7) for i in range(15)])
        for i in range(15):
            self.responder(simulado, 1000 + i, i < 8 or 10 <= i < 13)
        areas = {a['subject_id']: a for a in self.consultar()['subjects']}
        self.assertEqual(areas[42]['accuracy_percentage'], 80)
        self.assertEqual(areas[7]['accuracy_percentage'], 60)

    def test_finalizacao_real_atualiza_dashboard_sem_duplicar_credito(self):
        simulado = self.criar_prova(1, 1, concluida=False)
        self.responder(simulado, 100, True)
        self.responder(simulado, 200, False)
        self.assertEqual(self.consultar()['completed_exams'], 0)
        with connection.cursor() as cursor:
            cursor.execute('CREATE TABLE t_alternativa (cd_alternativa BIGINT, cd_questao BIGINT, in_correto BOOLEAN)')
            cursor.execute('INSERT INTO t_alternativa VALUES (1, 100, TRUE), (2, 100, FALSE), (3, 200, TRUE), (4, 200, FALSE)')
        try:
            url = f'/api/v1/mock-exams/{simulado}/submit/'
            payload = {'answers': [{'question_id': 100, 'alternative_id': 1}, {'question_id': 200, 'alternative_id': 4}]}
            self.assertEqual(self.client.post(url, payload, format='json').status_code, 201)
            depois = self.consultar()
            self.assertEqual(depois['completed_exams'], 1)
            self.assertEqual(depois['accuracy_percentage'], 50)
            self.assertEqual(depois['correct_answers'], 1)
            self.assertEqual(depois['incorrect_answers'], 1)
            self.assertEqual(self.client.post(url, payload, format='json').status_code, 409)
            self.assertEqual(self.consultar(), depois)
        finally:
            with connection.cursor() as cursor:
                cursor.execute('DROP TABLE t_alternativa')

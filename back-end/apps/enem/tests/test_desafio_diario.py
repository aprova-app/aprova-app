from unittest.mock import patch
from datetime import datetime, timezone as datetime_timezone
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth import get_user_model
from django.db import connection, connections, IntegrityError, transaction
from django.test import SimpleTestCase, TestCase, TransactionTestCase
from rest_framework.test import APIClient

from apps.enem.services.desafio_diario import (
    QuestoesInsuficientesError, obter_ou_criar_desafio, selecionar_questoes,
)


class SelecaoDesafioTest(SimpleTestCase):
    def setUp(self):
        self.questoes = [{"id": i, "subject_id": i // 5} for i in range(15)]

    def test_sem_historico_sorteia_cinco_sem_repeticao(self):
        resultado = selecionar_questoes(self.questoes, [])
        self.assertEqual(len({q["id"] for q in resultado}), 5)

    def test_uma_materia_seleciona_apenas_ela(self):
        resultado = selecionar_questoes(self.questoes, [1])
        self.assertEqual(len(resultado), 5)
        self.assertEqual({q["subject_id"] for q in resultado}, {1})

    def test_duas_materias_divide_em_tres_e_duas(self):
        resultado = selecionar_questoes(self.questoes, [0, 1])
        contagens = [sum(q["subject_id"] == materia for q in resultado) for materia in [0, 1]]
        self.assertEqual(sorted(contagens), [2, 3])
        self.assertEqual(len({q["id"] for q in resultado}), 5)

    def test_adapta_divisao_quando_uma_materia_tem_apenas_duas(self):
        questoes = self.questoes[:2] + self.questoes[5:8]
        with patch("apps.enem.services.desafio_diario.random.sample", side_effect=lambda itens, qtd: list(itens)[:qtd]):
            resultado = selecionar_questoes(questoes, [0, 1])
        self.assertEqual(sum(q["subject_id"] == 0 for q in resultado), 2)

    def test_falta_de_questoes_na_materia_nao_completa_com_outra(self):
        with self.assertRaises(QuestoesInsuficientesError):
            selecionar_questoes(self.questoes, [0, 9])

    def test_banco_insuficiente(self):
        with self.assertRaises(QuestoesInsuficientesError):
            selecionar_questoes(self.questoes[:4], [])


class DesafioFixtures:
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(
            email="desafio@example.com", password="senha-teste-123", nome="Aluno",
        )
        self.client = APIClient()
        self.client.force_authenticate(self.usuario)
        with connection.cursor() as cursor:
            cursor.execute("CREATE TABLE t_disciplina (ds_diciplina TEXT)")
            cursor.execute("INSERT INTO t_disciplina VALUES ('Matematica')")
            cursor.execute("CREATE TABLE t_questao (cd_questao BIGINT, cd_disciplina BIGINT)")
            cursor.execute("CREATE TABLE t_alternativa (cd_questao BIGINT, tx_texto TEXT, url_imagem TEXT, in_correto BOOLEAN, cd_alternativa BIGINT GENERATED ALWAYS AS IDENTITY)")
            cursor.execute("INSERT INTO t_questao SELECT i, 1 FROM generate_series(1, 6) i")
            cursor.execute("INSERT INTO t_alternativa (cd_questao, tx_texto, url_imagem, in_correto) SELECT i, 'Correta', NULL, TRUE FROM generate_series(1, 6) i")
            cursor.execute("INSERT INTO t_alternativa (cd_questao, tx_texto, url_imagem, in_correto) SELECT i, 'Incorreta', NULL, FALSE FROM generate_series(1, 6) i")

    def tearDown(self):
        with connection.cursor() as cursor:
            cursor.execute("DROP TABLE t_alternativa, t_questao, t_disciplina")


class PersistenciaDesafioTest(DesafioFixtures, TestCase):
    def test_cria_e_reutiliza_no_mesmo_dia(self):
        simulado, criado = obter_ou_criar_desafio(self.usuario.id)
        self.assertTrue(criado)
        self.assertEqual(obter_ou_criar_desafio(self.usuario.id), (simulado, False))
        with connection.cursor() as cursor:
            cursor.execute("SELECT nr_ordem FROM t_simulado_questao WHERE cd_simulado = %s ORDER BY nr_ordem", [simulado])
            self.assertEqual(cursor.fetchall(), [(1,), (2,), (3,), (4,), (5,)])
            cursor.execute("SELECT js_parametros ->> 'kind' FROM t_simulado WHERE cd_simulado = %s", [simulado])
            self.assertEqual(cursor.fetchone()[0], "DAILY_CHALLENGE")

    def test_falta_de_questoes_nao_deixa_registros(self):
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM t_alternativa WHERE cd_questao > 4")
        with self.assertRaises(QuestoesInsuficientesError):
            obter_ou_criar_desafio(self.usuario.id)
        with connection.cursor() as cursor:
            for tabela in ("t_simulado", "t_simulado_questao", "t_desafio_diario"):
                cursor.execute(f"SELECT count(*) FROM {tabela}")
                self.assertEqual(cursor.fetchone()[0], 0)

    def test_descarta_alternativas_vazias(self):
        with connection.cursor() as cursor:
            cursor.execute("UPDATE t_alternativa SET tx_texto = '' WHERE cd_questao = 6")
        simulado, _ = obter_ou_criar_desafio(self.usuario.id)
        with connection.cursor() as cursor:
            cursor.execute("SELECT cd_questao FROM t_simulado_questao WHERE cd_simulado = %s", [simulado])
            self.assertEqual({q[0] for q in cursor.fetchall()}, {1, 2, 3, 4, 5})

    def test_mudanca_de_dia_considera_fuso_de_sao_paulo(self):
        with patch("apps.enem.services.desafio_diario.timezone.now", return_value=datetime(2026, 10, 20, 2, 59, tzinfo=datetime_timezone.utc)):
            primeiro, _ = obter_ou_criar_desafio(self.usuario.id)
        with patch("apps.enem.services.desafio_diario.timezone.now", return_value=datetime(2026, 10, 20, 3, 0, tzinfo=datetime_timezone.utc)):
            segundo, criado = obter_ou_criar_desafio(self.usuario.id)
        self.assertTrue(criado)
        self.assertNotEqual(primeiro, segundo)

    def test_banco_impede_duplicacao_por_usuario_e_data(self):
        obter_ou_criar_desafio(self.usuario.id)
        with connection.cursor() as cursor:
            cursor.execute("INSERT INTO t_simulado (id_usuario, js_parametros) VALUES (%s, '{}'::jsonb) RETURNING cd_simulado", [self.usuario.id])
            simulado = cursor.fetchone()[0]
        with self.assertRaises(IntegrityError), transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO t_desafio_diario (cd_usuario, dt_referencia, cd_simulado) "
                    "SELECT cd_usuario, dt_referencia, %s FROM t_desafio_diario", [simulado],
                )

    def test_erro_ao_vincular_desafio_desfaz_simulado(self):
        with connection.cursor() as cursor:
            cursor.execute("ALTER TABLE t_desafio_diario ADD CONSTRAINT falha_teste CHECK (FALSE)")
        with self.assertRaises(IntegrityError):
            obter_ou_criar_desafio(self.usuario.id)
        with connection.cursor() as cursor:
            cursor.execute("SELECT count(*) FROM t_simulado")
            self.assertEqual(cursor.fetchone()[0], 0)

    def test_get_nao_cria_e_post_reutiliza(self):
        resposta = self.client.get("/api/v1/daily-challenge/")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["status"], "AVAILABLE")
        self.assertIsNone(resposta.data["id"])
        criado = self.client.post("/api/v1/daily-challenge/", {}, format="json")
        self.assertEqual(criado.status_code, 201)
        self.assertEqual(criado.data["status"], "IN_PROGRESS")
        repetido = self.client.post("/api/v1/daily-challenge/", {}, format="json")
        self.assertEqual(repetido.status_code, 200)
        self.assertEqual(repetido.data, criado.data)
        self.assertEqual(self.client.get("/api/v1/daily-challenge/").data, criado.data)

    def test_rotas_exigem_autenticacao(self):
        self.client.force_authenticate(user=None)
        self.assertIn(self.client.get("/api/v1/daily-challenge/").status_code, (401, 403))
        self.assertIn(self.client.post("/api/v1/daily-challenge/", {}).status_code, (401, 403))

    def test_api_informa_falta_de_questoes(self):
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM t_alternativa")
        resposta = self.client.post("/api/v1/daily-challenge/", {}, format="json")
        self.assertEqual(resposta.status_code, 422)
        self.assertIn("detail", resposta.data)
        self.assertEqual(self.client.get("/api/v1/daily-challenge/").data["status"], "AVAILABLE")

    def _finalizar_desafio(self, correto):
        simulado = self.client.post("/api/v1/daily-challenge/", {}, format="json").data["id"]
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT a.cd_questao, a.cd_alternativa FROM t_alternativa a "
                "JOIN t_simulado_questao sq ON sq.cd_questao = a.cd_questao "
                "WHERE sq.cd_simulado = %s AND a.in_correto = %s", [simulado, correto],
            )
            respostas = [{"question_id": q, "alternative_id": a} for q, a in cursor.fetchall()]
        url = f"/api/v1/mock-exams/{simulado}/submit/"
        resultado = self.client.post(url, {"answers": respostas}, format="json")
        self.assertEqual(resultado.status_code, 201)
        self.assertEqual(resultado.data["points"], 50)
        self.assertEqual(resultado.data["correct_answers"], 5 if correto else 0)
        self.assertEqual(self.client.post(url, {"answers": respostas}, format="json").status_code, 409)
        estado = self.client.get("/api/v1/daily-challenge/").data
        self.assertEqual(estado["status"], "COMPLETED")
        self.assertEqual(estado["points"], 50)
        self.assertEqual(self.client.post("/api/v1/daily-challenge/", {}).data, estado)
        self.assertEqual(self.client.get("/api/v1/practice/recommendation/").data["total_points"], 50)

    def test_premia_cinquenta_pontos_com_todos_acertos(self):
        self._finalizar_desafio(True)

    def test_premia_cinquenta_pontos_mesmo_sem_acertos(self):
        self._finalizar_desafio(False)

    def test_refazer_desafio_nao_credita_outros_cinquenta_pontos(self):
        self._finalizar_desafio(True)
        original = self.client.get("/api/v1/daily-challenge/").data["id"]
        resposta = self.client.post(f"/api/v1/mock-exams/{original}/retake/", {})
        self.assertEqual(resposta.status_code, 201)
        novo = resposta.data["id"]
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT a.cd_questao, a.cd_alternativa FROM t_alternativa a "
                "JOIN t_simulado_questao sq ON sq.cd_questao = a.cd_questao "
                "WHERE sq.cd_simulado = %s AND a.in_correto", [novo],
            )
            respostas = [{"question_id": q, "alternative_id": a} for q, a in cursor.fetchall()]
        finalizado = self.client.post(f"/api/v1/mock-exams/{novo}/submit/", {"answers": respostas}, format="json")
        self.assertEqual(finalizado.status_code, 201)
        self.assertEqual(finalizado.data["points"], 0)
        self.assertEqual(self.client.get("/api/v1/practice/recommendation/").data["total_points"], 50)
        self.assertEqual(self.client.get("/api/v1/daily-challenge/").data["id"], original)

    def test_escolhe_as_duas_maiores_taxas_de_erro_do_historico(self):
        with connection.cursor() as cursor:
            cursor.execute("INSERT INTO t_disciplina VALUES ('Natureza'), ('Portugues')")
            cursor.execute("UPDATE t_questao SET cd_disciplina = 2 WHERE cd_questao >= 4")
            cursor.execute("INSERT INTO t_questao SELECT i, 3 FROM generate_series(7, 11) i")
            cursor.execute("INSERT INTO t_alternativa (cd_questao, tx_texto, in_correto) SELECT i, 'Correta', TRUE FROM generate_series(7, 11) i")
            cursor.execute("INSERT INTO t_alternativa (cd_questao, tx_texto, in_correto) SELECT i, 'Incorreta', FALSE FROM generate_series(7, 11) i")
            cursor.execute("INSERT INTO t_simulado (id_usuario, js_parametros) VALUES (%s, '{}'::jsonb) RETURNING cd_simulado", [self.usuario.id])
            historico = cursor.fetchone()[0]
            cursor.execute("INSERT INTO t_simulado_questao (cd_simulado, cd_questao, nr_ordem) SELECT %s, cd_questao, cd_questao FROM t_questao", [historico])
            cursor.execute(
                "INSERT INTO t_resposta (cd_usuario, cd_simulado, cd_questao, cd_alternativa, in_acertou) "
                "SELECT %s, %s, cd_questao, cd_alternativa, in_correto FROM t_alternativa "
                "WHERE in_correto = (cd_questao >= 6 AND cd_questao <> 7)", [self.usuario.id, historico],
            )
            cursor.execute(
                "INSERT INTO t_resultado_simulado (cd_usuario, cd_simulado, nr_questoes, nr_respondidas, nr_acertos, nr_erros, vl_percentual) "
                "VALUES (%s, %s, 11, 11, 5, 6, 45.45)", [self.usuario.id, historico],
            )
        resposta = self.client.post("/api/v1/daily-challenge/", {}, format="json")
        self.assertEqual(resposta.status_code, 201)
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT q.cd_disciplina, count(*) FROM t_simulado_questao sq "
                "JOIN t_questao q ON q.cd_questao = sq.cd_questao WHERE sq.cd_simulado = %s "
                "GROUP BY q.cd_disciplina", [resposta.data["id"]],
            )
            contagens = dict(cursor.fetchall())
        self.assertEqual(set(contagens), {1, 2})
        self.assertEqual(sorted(contagens.values()), [2, 3])

    def test_desafio_privado_por_usuario(self):
        primeiro = self.client.post("/api/v1/daily-challenge/", {}).data["id"]
        outro = get_user_model().objects.create_user(email="outro@example.com", password="senha-123", nome="Outro")
        self.client.force_authenticate(outro)
        self.assertIsNone(self.client.get("/api/v1/daily-challenge/").data["id"])
        segundo = self.client.post("/api/v1/daily-challenge/", {}).data["id"]
        self.assertNotEqual(primeiro, segundo)
        self.assertEqual(self.client.post(f"/api/v1/mock-exams/{primeiro}/submit/", {"answers": [{"question_id": 1, "alternative_id": 1}]}, format="json").status_code, 403)


class ConcorrenciaDesafioTest(DesafioFixtures, TransactionTestCase):
    # Inclui as tabelas legadas relacionadas na limpeza do banco de testes.
    available_apps = ["apps.enem", "apps.usuarios"]

    def executar_em_paralelo(self, operacao):
        barreira = Barrier(2)

        def executar():
            try:
                barreira.wait(timeout=10)
                return operacao()
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            tarefas = [executor.submit(executar) for _ in range(2)]
            return [tarefa.result(timeout=20) for tarefa in tarefas]

    def test_criacao_simultanea_reutiliza_o_mesmo_desafio(self):
        resultados = self.executar_em_paralelo(lambda: obter_ou_criar_desafio(self.usuario.id))
        self.assertEqual(resultados[0][0], resultados[1][0])
        self.assertEqual(sorted(criado for _, criado in resultados), [False, True])

    def test_finalizacao_simultanea_credita_apenas_uma_vez(self):
        simulado, _ = obter_ou_criar_desafio(self.usuario.id)
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT a.cd_questao, a.cd_alternativa FROM t_alternativa a "
                "JOIN t_simulado_questao sq ON sq.cd_questao = a.cd_questao "
                "WHERE sq.cd_simulado = %s AND a.in_correto", [simulado],
            )
            respostas = [{"question_id": q, "alternative_id": a} for q, a in cursor.fetchall()]

        def finalizar():
            cliente = APIClient()
            cliente.force_authenticate(self.usuario)
            return cliente.post(f"/api/v1/mock-exams/{simulado}/submit/", {"answers": respostas}, format="json").status_code

        self.assertEqual(sorted(self.executar_em_paralelo(finalizar)), [201, 409])
        with connection.cursor() as cursor:
            cursor.execute("SELECT count(*), sum(nr_pontos) FROM t_resultado_simulado WHERE cd_simulado = %s", [simulado])
            self.assertEqual(cursor.fetchone(), (1, 50))

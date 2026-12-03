from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from rest_framework.test import APIClient


class MockExamAPITest(TestCase):
    def test_alternativa_com_imagem_usa_proxy_do_host_atual(self):
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE t_alternativa SET tx_texto = '-', url_imagem = %s WHERE cd_alternativa = 50",
                ["https://tactify.com.br/minio/aprova-images/2023/questions/10/a.png"],
            )
        criada = self.client.post('/api/v1/mock-exams/', self.filtros, format='json')
        self.assertEqual(criada.status_code, 201)
        detalhe = self.client.get(f"/api/v1/mock-exams/{criada.data['id']}/")
        alternativa = next(a for q in detalhe.data['questions']
                           for a in q['alternatives'] if a['id'] == 50)
        self.assertEqual(alternativa['image_url'], '/minio/aprova-images/2023/questions/10/a.png')
        self.assertEqual(alternativa['text'], '-')

    def test_enunciado_com_imagem_do_minio_usa_proxy_do_host_atual(self):
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE t_questao SET tx_enunciado = %s WHERE cd_questao = 11",
                ["Veja:\n\n![](http://tactify.com.br/minio/aprova-images//2010/questions/45/a.jpg)"],
            )
        criada = self.client.post('/api/v1/mock-exams/', self.filtros, format='json')
        self.assertEqual(criada.status_code, 201)
        detalhe = self.client.get(f"/api/v1/mock-exams/{criada.data['id']}/")
        questao = next(q for q in detalhe.data['questions'] if q['id'] == 11)
        self.assertEqual(questao['statement'],
                         "Veja:\n\n![](/minio/aprova-images//2010/questions/45/a.jpg)")

    def setUp(self):
        with connection.cursor() as cursor:
            cursor.execute("CREATE TABLE t_disciplina (ds_diciplina TEXT)")
            cursor.execute("CREATE TABLE t_idioma (ds_idioma TEXT)")
            cursor.execute("CREATE TABLE t_nivel_dificuldade (ds_nivel TEXT, vl_score_base DOUBLE PRECISION)")
            cursor.execute("CREATE TABLE t_edicao (cd_prova BIGINT, nr_edicao BIGINT)")
            cursor.execute(
                """CREATE TABLE t_questao (
                    cd_questao BIGINT, cd_edicao BIGINT, cd_disciplina BIGINT,
                    cd_idioma BIGINT, cd_nivel_dificuldade BIGINT,
                    nr_questao BIGINT, tx_enunciado TEXT, tx_introducao TEXT,
                    url_imagem TEXT
                )"""
            )
            cursor.execute(
                """CREATE TABLE t_alternativa (
                    cd_alternativa BIGINT, cd_questao BIGINT, ds_letra TEXT,
                    tx_texto TEXT, url_imagem TEXT, in_correto BOOLEAN, nr_ordem BIGINT
                )"""
            )
            cursor.execute("INSERT INTO t_edicao VALUES (1, 1)")
            cursor.execute(
                "INSERT INTO t_disciplina VALUES "
                "('ciencias-humanas'), ('ciencias-natureza'), ('linguagens'), ('matematica')"
            )
            cursor.execute("INSERT INTO t_idioma VALUES ('espanhol'), ('ingles'), ('-')")
            cursor.execute("INSERT INTO t_nivel_dificuldade VALUES ('Facil', 1), ('Medio', 2)")
            cursor.execute(
                """INSERT INTO t_questao VALUES
                   (10, 1, 3, 2, 2, 10, '![Figura](https://tactify.com.br/aprovapp/2023/questions/10/imagem.png)', NULL, NULL),
                   (11, 1, 3, 2, 2, 11, 'Segunda questao', NULL, NULL),
                   (12, 1, 4, 2, 2, 12, 'Terceira questao', NULL, NULL)"""
            )
            cursor.execute(
                """INSERT INTO t_alternativa VALUES
                   (50, 10, 'A', 'Resposta A', NULL, FALSE, 1),
                   (51, 10, 'B', 'Resposta B', NULL, TRUE, 2),
                   (52, 11, 'A', 'Resposta C', NULL, TRUE, 1),
                   (53, 11, 'B', 'Resposta D', NULL, FALSE, 2),
                   (54, 12, 'A', 'Resposta E', NULL, TRUE, 1),
                   (55, 12, 'B', 'Resposta F', NULL, FALSE, 2)"""
            )

        self.usuario = get_user_model().objects.create_user(
            email="aluno@example.com", password="senha-segura-123", nome="Aluno"
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.usuario)
        self.filtros = {
            "exam_id": 1, "edition_id": 1, "subject_id": 3,
            "language_id": 2, "difficulty_level_id": 2, "question_count": 2,
        }

    def tearDown(self):
        with connection.cursor() as cursor:
            cursor.execute("DROP TABLE t_alternativa")
            cursor.execute("DROP TABLE t_questao")
            cursor.execute("DROP TABLE t_edicao")
            cursor.execute("DROP TABLE t_nivel_dificuldade")
            cursor.execute("DROP TABLE t_idioma")
            cursor.execute("DROP TABLE t_disciplina")

    def test_criacao_e_detalhe_numeram_simulados_por_usuario(self):
        a = self.client.post('/api/v1/mock-exams/', self.filtros, format='json')
        self.assertEqual(a.status_code, 201)
        self.assertEqual(a.data['number'], 1)
        outro = get_user_model().objects.create_user(email='outra-conta@example.com', password='senha-segura-456', nome='Outro')
        self.client.force_authenticate(outro)
        b = self.client.post('/api/v1/mock-exams/', self.filtros, format='json')
        self.assertEqual(b.status_code, 201)
        self.assertNotEqual(a.data['id'], b.data['id'])
        self.assertEqual(b.data['number'], 1)
        self.assertEqual(self.client.get(f"/api/v1/mock-exams/{b.data['id']}/").data['number'], 1)
        self.assertEqual(self.client.get(f"/api/v1/mock-exams/{a.data['id']}/").status_code, 403)
        self.client.force_authenticate(self.usuario)
        c = self.client.post('/api/v1/mock-exams/', self.filtros, format='json')
        self.assertEqual(c.data['number'], 2)
        history = self.client.get('/api/v1/mock-exams/history/').data['results']
        self.assertEqual([(p['id'], p['number']) for p in history], [(c.data['id'], 2), (a.data['id'], 1)])

    def test_salva_recupera_e_atualiza_resposta_parcial(self):
        simulado = self._criar_simulado()
        url = f"/api/v1/mock-exams/{simulado}/answers/10/"
        self.assertEqual(self.client.put(url, {"alternative_id": 50}, format="json").status_code, 200)
        detalhe = self.client.get(f"/api/v1/mock-exams/{simulado}/").data
        self.assertEqual(detalhe["answers"], [{"question_id": 10, "alternative_id": 50}])
        self.assertNotIn("in_acertou", str(detalhe))
        self.assertEqual(self.client.put(url, {"alternative_id": 51}, format="json").status_code, 200)
        self.assertEqual(self.client.put(url, {"alternative_id": 51}, format="json").status_code, 200)
        self.assertEqual(self.client.get(f"/api/v1/mock-exams/{simulado}/").data["answers"], [{"question_id": 10, "alternative_id": 51}])
        with connection.cursor() as cursor:
            cursor.execute("SELECT count(*) FROM t_resposta WHERE cd_simulado = %s", [simulado])
            self.assertEqual(cursor.fetchone()[0], 1)
        self.assertEqual(self.client.get(f"/api/v1/mock-exams/{simulado}/result/").status_code, 404)
        resumo = self.client.get("/api/v1/practice/recommendation/").data
        self.assertEqual(resumo["total_points"], 0)
        self.assertEqual(resumo["subjects"], [])

    def test_corrige_respostas_salvas_sem_duplicar_registros(self):
        simulado = self._criar_simulado()
        self.client.put(f"/api/v1/mock-exams/{simulado}/answers/10/", {"alternative_id": 50}, format="json")
        correto = self._respostas_corretas(simulado)
        resultado = self.client.post(f"/api/v1/mock-exams/{simulado}/submit/", {"answers": correto}, format="json")
        self.assertEqual(resultado.status_code, 201)
        self.assertEqual(resultado.data["correct_answers"], 2)
        with connection.cursor() as cursor:
            cursor.execute("SELECT count(*) FROM t_resposta WHERE cd_simulado = %s", [simulado])
            self.assertEqual(cursor.fetchone()[0], 2)
        salvo = self.client.get(f"/api/v1/mock-exams/{simulado}/result/").data
        self.assertEqual(self.client.put(f"/api/v1/mock-exams/{simulado}/answers/10/", {"alternative_id": 50}, format="json").status_code, 409)
        self.assertEqual(self.client.get(f"/api/v1/mock-exams/{simulado}/result/").data, salvo)

    def test_resposta_parcial_recusa_alternativa_ou_questao_invalida(self):
        simulado = self._criar_simulado()
        for questao, alternativa in [(10, 52), (12, 54), (999, 50), (10, -1)]:
            resposta = self.client.put(f"/api/v1/mock-exams/{simulado}/answers/{questao}/", {"alternative_id": alternativa}, format="json")
            self.assertEqual(resposta.status_code, 400)
        self.assertEqual(self.client.get(f"/api/v1/mock-exams/{simulado}/").data["answers"], [])

    def test_resposta_parcial_exige_dono_e_autenticacao(self):
        simulado = self._criar_simulado()
        outro = get_user_model().objects.create_user(email="rascunho-outro@example.com", password="senha123", nome="Outro")
        self.client.force_authenticate(outro)
        url = f"/api/v1/mock-exams/{simulado}/answers/10/"
        self.assertEqual(self.client.put(url, {"alternative_id": 50}, format="json").status_code, 403)
        self.client.force_authenticate(user=None)
        self.assertIn(self.client.put(url, {"alternative_id": 50}, format="json").status_code, (401, 403))

    def test_finalizacao_incompleta_preserva_rascunho(self):
        simulado = self._criar_simulado()
        self.client.put(f"/api/v1/mock-exams/{simulado}/answers/10/", {"alternative_id": 50}, format="json")
        resposta = self.client.post(f"/api/v1/mock-exams/{simulado}/submit/", {"answers": [{"question_id": 10, "alternative_id": 50}]}, format="json")
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(self.client.get(f"/api/v1/mock-exams/{simulado}/").data["answers"], [{"question_id": 10, "alternative_id": 50}])

    def _finalizar_para_refazer(self):
        simulado = self._criar_simulado()
        resposta = self.client.post(f"/api/v1/mock-exams/{simulado}/submit/", {"answers": self._respostas_corretas(simulado)}, format="json")
        self.assertEqual(resposta.status_code, 201)
        return simulado

    def test_refazer_preserva_questoes_ordem_e_resultado_anterior(self):
        original = self._finalizar_para_refazer()
        resultado = self.client.get(f"/api/v1/mock-exams/{original}/result/").data
        resposta = self.client.post(f"/api/v1/mock-exams/{original}/retake/", {}, format="json")
        self.assertEqual(resposta.status_code, 201)
        novo = resposta.data["id"]
        self.assertNotEqual(novo, original)
        anterior = self.client.get(f"/api/v1/mock-exams/{original}/").data
        tentativa = self.client.get(f"/api/v1/mock-exams/{novo}/").data
        self.assertEqual(tentativa["questions"], anterior["questions"])
        self.assertEqual(tentativa["parameters"]["retake_of"], original)
        self.assertEqual(self.client.get(f"/api/v1/mock-exams/{original}/result/").data, resultado)
        self.assertEqual(self.client.get(f"/api/v1/mock-exams/{novo}/result/").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/mock-exams/history/").data["count"], 2)
        with connection.cursor() as cursor:
            cursor.execute("SELECT count(*) FROM t_resposta WHERE cd_simulado = %s", [novo])
            self.assertEqual(cursor.fetchone()[0], 0)
        finalizado = self.client.post(f"/api/v1/mock-exams/{novo}/submit/", {"answers": self._respostas_corretas(novo)}, format="json")
        self.assertEqual(finalizado.status_code, 201)

    def test_refazer_recusa_simulado_em_andamento(self):
        original = self._criar_simulado()
        self.assertEqual(self.client.post(f"/api/v1/mock-exams/{original}/retake/", {}).status_code, 409)
        self.assertEqual(self.client.get("/api/v1/mock-exams/history/").data["count"], 1)

    def test_refazer_exige_dono_e_autenticacao(self):
        original = self._finalizar_para_refazer()
        outro = get_user_model().objects.create_user(email="outro-retake@example.com", password="senha123", nome="Outro")
        self.client.force_authenticate(outro)
        self.assertEqual(self.client.post(f"/api/v1/mock-exams/{original}/retake/", {}).status_code, 403)
        self.client.force_authenticate(user=None)
        self.assertIn(self.client.post(f"/api/v1/mock-exams/{original}/retake/", {}).status_code, (401, 403))

    def test_refazer_inexistente(self):
        self.assertEqual(self.client.post("/api/v1/mock-exams/999999/retake/", {}).status_code, 404)

    def test_refazer_recusa_questao_incompleta_sem_criar_registro(self):
        original = self._finalizar_para_refazer()
        with connection.cursor() as cursor:
            cursor.execute("UPDATE t_alternativa SET tx_texto = '', url_imagem = NULL WHERE cd_alternativa = 50")
        resposta = self.client.post(f"/api/v1/mock-exams/{original}/retake/", {})
        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(self.client.get("/api/v1/mock-exams/history/").data["count"], 1)

    def _criar_simulado(self):
        resposta = self.client.post("/api/v1/mock-exams/", self.filtros, format="json")
        self.assertEqual(resposta.status_code, 201)
        return resposta.data["id"]

    def _respostas_corretas(self, simulado_id):
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select a.cd_questao, a.cd_alternativa
                from t_alternativa a
                join t_simulado_questao sq on sq.cd_questao = a.cd_questao
                where sq.cd_simulado = %s and a.in_correto = true
                order by a.cd_questao
                """,
                [simulado_id],
            )
            return [
                {"question_id": question_id, "alternative_id": alternative_id}
                for question_id, alternative_id in cursor.fetchall()
            ]

    def test_cria_e_consulta_simulado_sem_expor_gabarito(self):
        resposta = self.client.post("/api/v1/mock-exams/", self.filtros, format="json")
        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.data["question_count"], 2)

        simulado_id = resposta.data["id"]
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT nr_ordem FROM t_simulado_questao WHERE cd_simulado = %s ORDER BY nr_ordem",
                [simulado_id],
            )
            self.assertEqual([row[0] for row in cursor.fetchall()], [1, 2])

        consulta = self.client.get(f"/api/v1/mock-exams/{simulado_id}/")
        self.assertEqual(consulta.status_code, 200)
        self.assertEqual(len(consulta.data["questions"]), 2)
        self.assertEqual(consulta.data["questions"][0]["nr_ordem"], 1)
        statements = [questao["statement"] for questao in consulta.data["questions"]]
        self.assertTrue(any("https://enem.dev/" in statement for statement in statements))
        self.assertFalse(any("tactify.com.br" in statement for statement in statements))
        for questao in consulta.data["questions"]:
            for alternativa in questao["alternatives"]:
                self.assertNotIn("in_correto", alternativa)

        outro_usuario = get_user_model().objects.create_user(
            email="outro@example.com", password="senha-segura-123", nome="Outro"
        )
        self.client.force_authenticate(user=outro_usuario)
        self.assertEqual(self.client.get(f"/api/v1/mock-exams/{simulado_id}/").status_code, 403)

    def test_nao_cria_sem_questoes_suficientes(self):
        self.filtros["question_count"] = 3
        resposta = self.client.post("/api/v1/mock-exams/", self.filtros, format="json")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["status"], "NO_QUESTIONS_AVAILABLE")
        with connection.cursor() as cursor:
            cursor.execute("SELECT count(*) FROM t_simulado")
            self.assertEqual(cursor.fetchone()[0], 0)

    def test_cria_simulado_com_mais_de_uma_disciplina(self):
        filtros = {**self.filtros, "subject_ids": [3, 4], "question_count": 3}
        filtros.pop("subject_id")

        resposta = self.client.post("/api/v1/mock-exams/", filtros, format="json")

        self.assertEqual(resposta.status_code, 201)
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT q.cd_disciplina, count(*)
                   FROM t_simulado_questao sq
                   JOIN t_questao q ON q.cd_questao = sq.cd_questao
                   WHERE sq.cd_simulado = %s
                   GROUP BY q.cd_disciplina""",
                [resposta.data["id"]],
            )
            self.assertEqual(sorted(row[1] for row in cursor.fetchall()), [1, 2])

    def test_sorteio_por_quantidade_total_garante_uma_questao_por_materia(self):
        with connection.cursor() as cursor:
            cursor.execute(
                """INSERT INTO t_questao VALUES
                   (13, 1, 3, 2, 2, 13, 'Quarta questao', NULL, NULL)"""
            )
            cursor.execute("INSERT INTO t_alternativa VALUES (60, 13, 'A', 'Sim', NULL, TRUE, 1), (61, 13, 'B', 'Nao', NULL, FALSE, 2)")
        filtros = {**self.filtros, "subject_ids": [3, 4], "question_count": 4}
        filtros.pop("subject_id")

        resposta = self.client.post("/api/v1/mock-exams/", filtros, format="json")

        self.assertEqual(resposta.status_code, 201)
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT q.cd_disciplina, count(*)
                   FROM t_simulado_questao sq
                   JOIN t_questao q ON q.cd_questao = sq.cd_questao
                   WHERE sq.cd_simulado = %s
                   GROUP BY q.cd_disciplina""",
                [resposta.data["id"]],
            )
            self.assertEqual(sorted(row[1] for row in cursor.fetchall()), [1, 3])

    def test_cria_simulado_com_quantidade_por_materia(self):
        filtros = {
            **self.filtros,
            "subject_question_counts": [
                {"subject_id": 3, "question_count": 1},
                {"subject_id": 4, "question_count": 1},
            ],
        }
        filtros.pop("subject_id")
        filtros.pop("question_count")

        resposta = self.client.post("/api/v1/mock-exams/", filtros, format="json")

        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.data["question_count"], 2)
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT q.cd_disciplina, count(*)
                   FROM t_simulado_questao sq
                   JOIN t_questao q ON q.cd_questao = sq.cd_questao
                   WHERE sq.cd_simulado = %s
                   GROUP BY q.cd_disciplina
                   ORDER BY q.cd_disciplina""",
                [resposta.data["id"]],
            )
            self.assertEqual(cursor.fetchall(), [(3, 1), (4, 1)])

    def test_recusa_quantidade_por_materia_indisponivel(self):
        filtros = {
            **self.filtros,
            "subject_question_counts": [
                {"subject_id": 3, "question_count": 2},
                {"subject_id": 4, "question_count": 2},
            ],
        }
        filtros.pop("subject_id")
        filtros.pop("question_count")

        resposta = self.client.post("/api/v1/mock-exams/", filtros, format="json")

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["status"], "NO_QUESTIONS_AVAILABLE")

    def test_exige_ao_menos_uma_questao_por_disciplina(self):
        filtros = {**self.filtros, "subject_ids": [3, 4], "question_count": 1}
        filtros.pop("subject_id")

        resposta = self.client.post("/api/v1/mock-exams/", filtros, format="json")

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("question_count", resposta.data)

    def test_recusa_usuario_diferente(self):
        self.filtros["user_id"] = self.usuario.id + 1
        resposta = self.client.post("/api/v1/mock-exams/", self.filtros, format="json")
        self.assertEqual(resposta.status_code, 403)

    def test_informa_filtros_inexistentes(self):
        self.filtros["subject_id"] = 99
        self.filtros["language_id"] = 98
        resposta = self.client.post("/api/v1/mock-exams/", self.filtros, format="json")
        self.assertEqual(resposta.status_code, 404)
        self.assertEqual(resposta.data["fields"], ["language_id", "subject_ids"])

    def test_exige_um_dos_formatos_de_disciplina(self):
        self.filtros.pop("subject_id")
        resposta = self.client.post("/api/v1/mock-exams/", self.filtros, format="json")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("subject_ids", resposta.data)

    def test_recusa_os_dois_formatos_de_disciplina_juntos(self):
        self.filtros["subject_ids"] = [3, 4]
        resposta = self.client.post("/api/v1/mock-exams/", self.filtros, format="json")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("subject_ids", resposta.data)

    def test_consulta_resultado_apos_finalizar_simulado(self):
        simulado_id = self._criar_simulado()

        antes = self.client.get(f"/api/v1/mock-exams/{simulado_id}/result/")
        self.assertEqual(antes.status_code, 404)

        finalizacao = self.client.post(
            f"/api/v1/mock-exams/{simulado_id}/submit/",
            {"answers": self._respostas_corretas(simulado_id)},
            format="json",
        )
        self.assertEqual(finalizacao.status_code, 201)

        resultado = self.client.get(f"/api/v1/mock-exams/{simulado_id}/result/")
        self.assertEqual(resultado.status_code, 200)
        self.assertEqual(resultado.data["status"], "COMPLETED")
        self.assertEqual(resultado.data["correct_answers"], 2)
        self.assertEqual(resultado.data["score_percentage"], 100.0)
        self.assertEqual(len(resultado.data["answers"]), 2)

    def test_recusa_finalizacao_com_resposta_incompleta(self):
        simulado_id = self._criar_simulado()
        resposta = self.client.post(
            f"/api/v1/mock-exams/{simulado_id}/submit/",
            {"answers": [{"question_id": 10, "alternative_id": 51}]},
            format="json",
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("cada questao", resposta.data["detail"])
        with connection.cursor() as cursor:
            cursor.execute("SELECT count(*) FROM t_resposta")
            self.assertEqual(cursor.fetchone()[0], 0)

    def test_recusa_alternativa_de_outra_questao(self):
        simulado_id = self._criar_simulado()
        respostas = self._respostas_corretas(simulado_id)
        respostas[0]["alternative_id"] = 999

        resposta = self.client.post(
            f"/api/v1/mock-exams/{simulado_id}/submit/",
            {"answers": respostas},
            format="json",
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(resposta.data["question_ids"], [respostas[0]["question_id"]])

    def test_recusa_finalizacao_por_outro_usuario(self):
        simulado_id = self._criar_simulado()
        outro_usuario = get_user_model().objects.create_user(
            email="outro@example.com", password="senha-segura-123", nome="Outro"
        )
        self.client.force_authenticate(user=outro_usuario)

        resposta = self.client.post(
            f"/api/v1/mock-exams/{simulado_id}/submit/",
            {"answers": self._respostas_corretas(simulado_id)},
            format="json",
        )

        self.assertEqual(resposta.status_code, 403)

    def test_recusa_segunda_finalizacao_do_mesmo_simulado(self):
        simulado_id = self._criar_simulado()
        respostas = {"answers": self._respostas_corretas(simulado_id)}

        primeira = self.client.post(
            f"/api/v1/mock-exams/{simulado_id}/submit/",
            respostas,
            format="json",
        )
        segunda = self.client.post(
            f"/api/v1/mock-exams/{simulado_id}/submit/",
            respostas,
            format="json",
        )

        self.assertEqual(primeira.status_code, 201)
        self.assertEqual(segunda.status_code, 409)

    def test_pontos_por_dificuldade_e_credito_unico(self):
        with connection.cursor() as cursor:
            cursor.execute("INSERT INTO t_nivel_dificuldade VALUES ('Dificil', 3)")
        for nivel, pontos in [(1, 20), (2, 40), (3, 60)]:
            with connection.cursor() as cursor:
                cursor.execute("UPDATE t_questao SET cd_nivel_dificuldade = %s", [nivel])
            self.filtros["difficulty_level_id"] = nivel
            simulado_id = self._criar_simulado()
            respostas = {"answers": self._respostas_corretas(simulado_id)}
            finalizado = self.client.post(f"/api/v1/mock-exams/{simulado_id}/submit/", respostas, format="json")
            self.assertEqual(finalizado.status_code, 201)
            self.assertEqual(finalizado.data["points"], pontos)
            self.assertEqual(self.client.post(f"/api/v1/mock-exams/{simulado_id}/submit/", respostas, format="json").status_code, 409)
        resumo = self.client.get("/api/v1/practice/recommendation/")
        self.assertEqual(resumo.data["total_points"], 120)
        self.assertIsNone(resumo.data["recommended_subject"])

    def test_historico_privado_e_recomendacao_por_erros(self):
        simulado_id = self._criar_simulado()
        respostas = self._respostas_corretas(simulado_id)
        next(r for r in respostas if r["question_id"] == 10)["alternative_id"] = 50
        finalizado = self.client.post(f"/api/v1/mock-exams/{simulado_id}/submit/", {"answers": respostas}, format="json")
        self.assertEqual(finalizado.status_code, 201)
        historico = self.client.get("/api/v1/mock-exams/history/")
        self.assertEqual(historico.status_code, 200)
        self.assertEqual(historico.data["count"], 1)
        self.assertEqual(historico.data["results"][0]["points"], 20)
        recomendacao = self.client.get("/api/v1/practice/recommendation/")
        self.assertEqual(recomendacao.data["recommended_subject"]["subject_id"], 3)
        self.assertEqual(recomendacao.data["recommended_subject"]["error_percentage"], 50)
        pratica = self.client.post("/api/v1/practice/", {"mode": "recommended", "question_count": 2}, format="json")
        self.assertEqual(pratica.status_code, 201)
        with connection.cursor() as cursor:
            cursor.execute("SELECT q.cd_disciplina FROM t_simulado_questao sq JOIN t_questao q ON q.cd_questao = sq.cd_questao WHERE sq.cd_simulado = %s", [pratica.data["id"]])
            self.assertEqual(cursor.fetchall(), [(3,), (3,)])
        outro = get_user_model().objects.create_user(email="historico@example.com", nome="Outro")
        self.client.force_authenticate(outro)
        self.assertEqual(self.client.get("/api/v1/mock-exams/history/").data["count"], 0)
        self.assertIsNone(self.client.get("/api/v1/practice/recommendation/").data["recommended_subject"])

    def test_pratica_aleatoria_entre_edicoes_e_pontos_mistos(self):
        with connection.cursor() as cursor:
            cursor.execute("INSERT INTO t_questao VALUES (13, 99, 4, 3, 3, 1, 'Outra edicao', NULL, NULL)")
            cursor.execute("INSERT INTO t_alternativa VALUES (60, 13, 'A', 'Sim', NULL, TRUE, 1), (61, 13, 'B', 'Nao', NULL, FALSE, 2)")
        pratica = self.client.post("/api/v1/practice/", {"mode": "random", "question_count": 4}, format="json")
        self.assertEqual(pratica.status_code, 201)
        respostas = self._respostas_corretas(pratica.data["id"])
        resultado = self.client.post(f"/api/v1/mock-exams/{pratica.data['id']}/submit/", {"answers": respostas}, format="json")
        self.assertEqual(resultado.data["points"], 90)
        self.assertEqual(len(self.client.get(f"/api/v1/mock-exams/{pratica.data['id']}/").data["questions"]), 4)

    def test_pratica_sem_historico_e_quantidade_invalida(self):
        self.assertEqual(self.client.post("/api/v1/practice/", {"mode": "recommended", "question_count": 1}, format="json").status_code, 400)
        self.assertEqual(self.client.post("/api/v1/practice/", {"mode": "random", "question_count": 181}, format="json").status_code, 400)
        self.assertEqual(self.client.post("/api/v1/practice/", {"mode": "random", "question_count": 4}, format="json").status_code, 422)
        self.client.force_authenticate(user=None)
        self.assertIn(self.client.get("/api/v1/mock-exams/history/").status_code, [401, 403])
        self.assertIn(self.client.post("/api/v1/practice/", {"mode": "random", "question_count": 1}, format="json").status_code, [401, 403])

    def test_geracao_exclui_alternativas_incompletas_e_gabarito_invalido(self):
        for texto, imagem, correto in [("-", None, False), ("", None, False), ("Resposta", None, True)]:
            with self.subTest(texto=texto, correto=correto):
                with connection.cursor() as cursor:
                    cursor.execute("UPDATE t_alternativa SET tx_texto = %s, url_imagem = %s, in_correto = %s WHERE cd_alternativa = 50", [texto, imagem, correto])
                resposta = self.client.post("/api/v1/mock-exams/", self.filtros, format="json")
                self.assertEqual(resposta.data["status"], "NO_QUESTIONS_AVAILABLE")
        with connection.cursor() as cursor:
            cursor.execute("UPDATE t_alternativa SET tx_texto = '-', url_imagem = 'https://example.com/figura.png', in_correto = false WHERE cd_alternativa = 50")
        resposta = self.client.post("/api/v1/mock-exams/", self.filtros, format="json")
        self.assertEqual(resposta.status_code, 201)
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM t_alternativa WHERE cd_questao = 10")
        resposta = self.client.post("/api/v1/mock-exams/", self.filtros, format="json")
        self.assertEqual(resposta.data["status"], "NO_QUESTIONS_AVAILABLE")

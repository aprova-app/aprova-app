"""Execute com manage.py shell; todos os registros de teste sao revertidos."""
from django.contrib.auth import get_user_model
from django.db import connection, transaction
from rest_framework.test import APIClient


with transaction.atomic():
    usuario = get_user_model().objects.create_user(
        email="validacao-seed-temporaria@example.invalid", nome="Validacao temporaria"
    )
    client = APIClient()
    client.force_authenticate(usuario)
    base = {"exam_id": 1, "edition_id": 1, "language_id": 3, "difficulty_level_id": 2}
    modos = [
        {"subject_ids": [1, 4], "question_count": 5},
        {"subject_question_counts": [
            {"subject_id": 1, "question_count": 2},
            {"subject_id": 4, "question_count": 3},
        ]},
    ]
    for filtros in modos:
        criado = client.post("/api/v1/mock-exams/", {**base, **filtros}, format="json")
        assert criado.status_code == 201, criado.data
        simulado_id = criado.data["id"]
        detalhe = client.get(f"/api/v1/mock-exams/{simulado_id}/")
        assert detalhe.status_code == 200, detalhe.data
        assert len(detalhe.data["questions"]) == 5
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT q.cd_disciplina, count(*) FROM t_simulado_questao sq
                   JOIN t_questao q ON q.cd_questao = sq.cd_questao
                   WHERE sq.cd_simulado = %s GROUP BY q.cd_disciplina""", [simulado_id]
            )
            distribuicao = dict(cursor.fetchall())
            assert set(distribuicao) == {1, 4}, distribuicao
            if "subject_question_counts" in filtros:
                assert distribuicao == {1: 2, 4: 3}, distribuicao
            cursor.execute(
                """SELECT a.cd_questao, a.cd_alternativa FROM t_alternativa a
                   JOIN t_simulado_questao sq ON sq.cd_questao = a.cd_questao
                   WHERE sq.cd_simulado = %s AND a.in_correto""", [simulado_id]
            )
            respostas = [{"question_id": q, "alternative_id": a} for q, a in cursor.fetchall()]
            cursor.execute(
                """SELECT cd_alternativa FROM t_alternativa
                   WHERE cd_questao = %s AND NOT in_correto
                   ORDER BY nr_ordem LIMIT 1""", [respostas[0]["question_id"]]
            )
            respostas[0]["alternative_id"] = cursor.fetchone()[0]
        enviado = client.post(f"/api/v1/mock-exams/{simulado_id}/submit/", {"answers": respostas}, format="json")
        assert enviado.status_code == 201, enviado.data
        resultado = client.get(f"/api/v1/mock-exams/{simulado_id}/result/")
        assert resultado.status_code == 200, resultado.data
        assert resultado.data["correct_answers"] == 4
        assert resultado.data["incorrect_answers"] == 1
        assert resultado.data["score_percentage"] == 80
        assert resultado.data["points"] == 80
        assert len(resultado.data["answers"]) == 5
        assert sum(a["is_correct"] for a in resultado.data["answers"]) == 4
        repetido = client.post(
            f"/api/v1/mock-exams/{simulado_id}/submit/", {"answers": respostas}, format="json"
        )
        assert repetido.status_code == 409, repetido.data
        with connection.cursor() as cursor:
            cursor.execute("SELECT count(*) FROM t_resposta WHERE cd_simulado = %s", [simulado_id])
            assert cursor.fetchone()[0] == 5
            cursor.execute("SELECT count(*) FROM t_resultado_simulado WHERE cd_simulado = %s", [simulado_id])
            assert cursor.fetchone()[0] == 1
        print("OK: geracao, distribuicao", distribuicao, "correcao e persistencia")
    historico = client.get("/api/v1/mock-exams/history/")
    assert historico.status_code == 200 and historico.data["count"] == 2, historico.data
    recomendacao = client.get("/api/v1/practice/recommendation/")
    assert recomendacao.status_code == 200, recomendacao.data
    assert recomendacao.data["total_points"] == 160, recomendacao.data
    assert recomendacao.data["recommended_subject"] is not None, recomendacao.data
    for modo in ("recommended", "random"):
        pratica = client.post("/api/v1/practice/", {"mode": modo, "question_count": 3}, format="json")
        assert pratica.status_code == 201, pratica.data
        consulta = client.get(f"/api/v1/mock-exams/{pratica.data['id']}/")
        assert len(consulta.data["questions"]) == 3
    print("OK: historico privado, 160 pontos, recomendacao e praticas com seed real")
    transaction.set_rollback(True)
print("Validacao concluida; registros temporarios revertidos.")

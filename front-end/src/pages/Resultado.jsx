import { useEffect, useState } from "react";
import { useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { buscarSimulado, buscarResultado } from "../services/mockExamService";
import ReactMarkdown from "react-markdown";
import remarkBreaks from "remark-breaks";
import AlternativeContent from "../components/AlternativeContent";
import EssayFeedback from "../components/EssayFeedback";

import Sidebar from "../components/Sidebar";
import Header from "../components/Header";
import PageTitle from "../components/PageTitle";

export default function Resultado() {
  const [params] = useSearchParams();
  return <ResultadoDetalhe key={params.get("simulado") || "sem-simulado"} />;
}

function ResultadoDetalhe() {
  const location = useLocation();
  const navigate = useNavigate();

  const [params] = useSearchParams();
  const id = params.get("simulado");
  const [resultado, setResultado] = useState(null);
  const [erro, setErro] = useState("");
  useEffect(() => {
    if (!id) return;
    let ativo = true;
    Promise.all([buscarSimulado(id), buscarResultado(id)]).then(([simulado, salvo]) => {
      if (!ativo) return;
      const porQuestao = Object.fromEntries(salvo.answers.map(a => [a.question_id, a]));
      setResultado({
        totalQuestoes: salvo.total_questions,
        acertos: salvo.correct_answers,
        erros: salvo.incorrect_answers,
        taxaAcerto: salvo.score_percentage,
        pontos: salvo.points || 0,
        redacao: simulado.essay,
        erroRedacao: simulado.essay_error,
        tempo: location.state?.tempo || "--:--",
        questoes: simulado.questions.map(q => ({ ...q, correct_answer: porQuestao[q.id]?.correct_alternative_id })),
        respostas: Object.fromEntries(salvo.answers.map(a => [a.question_id, a.selected_alternative_id])),
      });
    }).catch(error => { if (ativo) setErro(error.message); });
    return () => { ativo = false; };
  }, [id, location.state?.tempo]);

  const {
    totalQuestoes = 0,
    acertos = 0,
    erros = 0,
    taxaAcerto = 0,
    pontos = 0,
    tempo = "00:00",
    questoes = [],
    respostas = {},
  } = resultado || {};

  if (!resultado) return <main className="p-8"><p role={erro ? "alert" : "status"}>{erro || (id ? "Carregando resultado..." : "Selecione um simulado finalizado.")}</p><button onClick={() => navigate("/simulado")}>Voltar para Simulados</button></main>;

  return (
    <div className="flex min-h-screen flex-col lg:flex-row bg-[#F5F7FB]">

      <Sidebar />

      <main className="min-w-0 flex-1 p-4 sm:p-6 lg:p-8">

        <Header />

        <PageTitle
          titulo="Resultado do Simulado"
          descricao="Confira seu desempenho neste simulado."
        />
        <section className="mt-6">
          <p className="mt-3 font-semibold text-green-700">+{pontos + (resultado.redacao?.points || 0)} pontos conquistados</p>
          {resultado.redacao && <p className="mt-2 text-sm text-brand-muted">Questões: {pontos} pontos · Redação: {resultado.redacao.points ?? "aguardando análise"}{resultado.redacao.points != null ? " pontos" : ""}</p>}
          <button type="button" onClick={() => navigate("/provas")} className="mt-3 text-sm text-brand underline">Ver minhas provas</button>
          <button type="button" onClick={() => navigate("/exercicios")} className="ml-5 mt-3 text-sm text-brand underline">Praticar questões</button>
        </section>

        <section className="max-w-4xl mx-auto mt-10 space-y-6">
          {resultado.redacao && <EssayFeedback key={resultado.redacao.id} essayId={resultado.redacao.id} onAtualizar={redacao => setResultado(atual => ({ ...atual, redacao }))} />}
          {resultado.erroRedacao && <p role="alert" className="rounded-xl border border-brand-border bg-white p-5 text-brand-muted">{resultado.erroRedacao}</p>}

          {/* RESUMO */}

          <div className="bg-white rounded-3xl border border-brand-border shadow-sm p-4 sm:p-8">

            <div className="text-center">

              <p className="text-sm font-semibold text-brand-muted uppercase">
                Taxa de Acerto
              </p>

              <h2 className="text-4xl font-bold sm:text-6xl text-[#005CB9] mt-3">
                {taxaAcerto}%
              </h2>

              <p className="text-gray-500 mt-2">
                {taxaAcerto >= 70
                  ? "Bom trabalho!"
                  : "Continue praticando!"}
              </p>

            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-10">

              <div className="bg-brand-soft rounded-2xl p-5 text-center">
                <p className="text-sm text-brand-muted">
                  Questões
                </p>

                <strong className="block text-2xl text-brand mt-2">
                  {totalQuestoes}
                </strong>
              </div>

              <div className="bg-green-50 rounded-2xl p-5 text-center">
                <p className="text-sm text-green-700">
                  Acertos
                </p>

                <strong className="block text-2xl text-green-600 mt-2">
                  {acertos}
                </strong>
              </div>

              <div className="bg-red-50 rounded-2xl p-5 text-center">
                <p className="text-sm text-red-700">
                  Erros
                </p>

                <strong className="block text-2xl text-red-500 mt-2">
                  {erros}
                </strong>
              </div>

            </div>

            <div className="mt-8 border-t border-brand-border pt-6">

              <div className="flex flex-wrap justify-between gap-2">
                <span className="text-brand-muted">
                  Tempo utilizado
                </span>

                <strong className="text-brand-text">
                  {tempo}
                </strong>
              </div>

            </div>

          </div>

          {/* REVISÃO DAS RESPOSTAS */}

          <div className="bg-white rounded-3xl border border-brand-border shadow-sm p-4 sm:p-8">

            <h2 className="text-xl font-bold text-brand mb-6">
              Revisar respostas
            </h2>

            <div className="space-y-4">

              {questoes.map((questao) => {

                const respostaSelecionada =
                  respostas[questao.id];

                const alternativaSelecionada =
                  questao.alternatives.find(
                    (alternativa) =>
                      alternativa.id ===
                      respostaSelecionada
                  );

                const alternativaCorreta =
                  questao.alternatives.find(
                    (alternativa) =>
                      alternativa.id ===
                      questao.correct_answer
                  );

                const acertou =
                  respostaSelecionada ===
                  questao.correct_answer;

                return (
                  <div
                    key={questao.id}
                    className={`rounded-2xl border p-3 sm:p-5 ${
                      acertou
                        ? "border-green-300 bg-green-50"
                        : "border-red-300 bg-red-50"
                    }`}
                  >

                    <div className="flex items-center justify-between gap-4">

                      <h3 className="font-semibold text-brand-text">
                        Questão {questao.nr_ordem}
                      </h3>

                      <span
                        className={`text-sm font-semibold ${
                          acertou
                            ? "text-green-600"
                            : "text-red-600"
                        }`}
                      >
                        {acertou
                          ? "✓ Acertou"
                          : "✕ Errou"}
                      </span>

                    </div>

                    <div className="mt-3 text-sm text-brand-text break-words [&_img]:max-w-full">
                      <ReactMarkdown remarkPlugins={[remarkBreaks]}>{questao.statement || ""}</ReactMarkdown>
                    </div>

                    <div className="mt-4 space-y-2 text-sm">

                      <div>
                        <strong>
                          Sua resposta:
                        </strong>{" "}
                        {alternativaSelecionada ? <><span>{alternativaSelecionada.letter}</span><AlternativeContent alternativa={alternativaSelecionada} /></> : "Não respondida"}
                      </div>

                      <div>
                        <strong>
                          Resposta correta:
                        </strong>{" "}
                        {alternativaCorreta ? <><span>{alternativaCorreta.letter}</span><AlternativeContent alternativa={alternativaCorreta} /></> : "--"}
                      </div>

                    </div>

                  </div>
                );
              })}

            </div>

          </div>

          {/* BOTÃO */}

          <button
            type="button"
            onClick={() => navigate("/simulado")}
            className="w-full rounded-xl bg-[#005CB9] px-5 py-3 font-semibold text-white hover:bg-blue-700 transition"
          >
            Voltar para Simulados
          </button>

        </section>

      </main>

    </div>
  );
}

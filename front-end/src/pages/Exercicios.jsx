import { buscarSimulado, buscarResultado, salvarResposta, finalizarSimulado as enviarRespostas } from "../services/mockExamService";
import { useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { useSimulado } from "../context/SimuladoContext";

import Sidebar from "../components/Sidebar";
import Header from "../components/Header";
import PageTitle from "../components/PageTitle";
import QuestionCard from "../components/QuestionCard";
import ExercisePagination from "../components/ExercisePagination";
import ExerciseProgressCard from "../components/ExerciseProgressCard";
import ExerciseSessionCard from "../components/ExerciseSessionCard";
import QuestionMapCard from "../components/QuestionMapCard";
import ExerciseInfoCard from "../components/ExerciseInfoCard";
import PracticeHub from "../components/PracticeHub";
import EssayEditor from "../components/EssayEditor";

export default function Exercicios() {
  const [params] = useSearchParams();
  return <ExercicioSessao key={params.get("simulado") || "pratica"} />;
}

function ExercicioSessao() {
  const navigate = useNavigate();
  const { setSimulado } = useSimulado();
  const [simulado, setSimuladoLocal] = useState(null);
  const [params] = useSearchParams();
  const simuladoId = params.get("simulado");

  const questoes = simulado?.questions || [];

  const [questaoAtual, setQuestaoAtual] = useState(0);
  const [respostas, setRespostas] = useState({});
  const [segundos, setSegundos] = useState(0);

  const [carregando, setCarregando] = useState(Boolean(simuladoId));
  const [enviando, setEnviando] = useState(false);
  const [salvando, setSalvando] = useState(false);
  const gravacaoEmAndamento = useRef(false);
  const [erro, setErro] = useState("");
  const [mostrarRedacao, setMostrarRedacao] = useState(false);

  useEffect(() => {
    if (!simuladoId) return;
    let ativo = true;
    buscarSimulado(simuladoId).then(async dados => {
      let resultado = null;
      try { resultado = await buscarResultado(simuladoId); }
      catch (error) { if (error.status !== 404) throw error; }
      if (!ativo) return;
      setSimuladoLocal(dados);
      setRespostas(Object.fromEntries((dados.answers || []).map(r => [r.question_id, r.alternative_id])));
      setSimulado(dados);
      if (resultado) navigate(`/resultado?simulado=${simuladoId}`, { replace: true });
    }).catch(error => { if (ativo) setErro(error.message); })
      .finally(() => { if (ativo) setCarregando(false); });
    return () => { ativo = false; };
  }, [simuladoId, setSimulado, navigate]);

  useEffect(() => {
    if (!simuladoId || !simulado || carregando || enviando) return;
    const intervalo = setInterval(() => setSegundos(atual => atual + 1), 1000);
    return () => clearInterval(intervalo);
  }, [simuladoId, simulado, carregando, enviando]);

  const tempoFormatado = `${String(Math.floor(segundos / 60)).padStart(2, "0")}:${String(segundos % 60).padStart(2, "0")}`;
  const questao = questoes[questaoAtual];
  const respondidas = Object.keys(respostas).length;
  const taxaAcerto = null;
  const selecionarResposta = async alternativaId => {
    if (enviando || gravacaoEmAndamento.current) return;
    const questaoId = questao.id;
    const anterior = respostas[questaoId];
    gravacaoEmAndamento.current = true;
    setSalvando(true);
    setErro("");
    setRespostas(atual => ({ ...atual, [questaoId]: alternativaId }));
    try {
      await salvarResposta(simulado.id, questaoId, alternativaId);
    } catch (error) {
      setRespostas(atual => {
        const recuperadas = { ...atual };
        if (anterior === undefined) delete recuperadas[questaoId];
        else recuperadas[questaoId] = anterior;
        return recuperadas;
      });
      if (error.status === 409) navigate(`/resultado?simulado=${simulado.id}`);
      else setErro(`Não foi possível salvar a resposta. ${error.message} Selecione novamente.`);
    } finally {
      gravacaoEmAndamento.current = false;
      setSalvando(false);
    }
  };
  const irParaQuestao = indice => {
    if (!enviando && !gravacaoEmAndamento.current && indice >= 0 && indice < questoes.length) {
      setQuestaoAtual(indice);
      setMostrarRedacao(false);
    }
  };
  async function finalizarSimulado(dadosRedacao) {
    if (enviando || gravacaoEmAndamento.current || respondidas !== questoes.length) return;
    if (simulado.parameters?.include_essay && !dadosRedacao) {
      setMostrarRedacao(true);
      return;
    }
    setEnviando(true);
    setErro("");
    try {
      await enviarRespostas(simulado.id, questoes.map(q => ({
        question_id: q.id, alternative_id: respostas[q.id],
      })), dadosRedacao);
      navigate(`/resultado?simulado=${simulado.id}`, { state: { tempo: tempoFormatado } });
    } catch (error) {
      if (error.status === 409 && !simulado.parameters?.include_essay) navigate(`/resultado?simulado=${simulado.id}`);
      else { setErro(error.message); if (dadosRedacao) throw error; }
    } finally { setEnviando(false); }
  }

  if (!simuladoId) return <PracticeHub />;

  if (carregando || !questao) return (
    <main className="p-8">
      {carregando ? <p>Carregando simulado...</p> : <button onClick={() => navigate("/simulado")}>Gerar simulado</button>}
      {erro && <p role="alert">{erro}</p>}
    </main>
  );

  return (
    <div className="flex min-h-screen flex-col lg:flex-row bg-[#F5F7FB]">

      {/* Menu lateral */}
      <Sidebar />

      {/* Conteúdo principal */}
      <main className="min-w-0 flex-1 p-4 sm:p-6 lg:p-8">

        <Header />
        {erro && <p role="alert" className="text-red-700">{erro}</p>}
        {enviando && <p role="status">Finalizando simulado...</p>}
        {salvando && <p role="status">Salvando resposta...</p>}

        <PageTitle
          titulo="Exercícios"
          descricao="Resolva questões e pratique seus conhecimentos."
        />

        {/* Conteúdo */}
        <section className="grid grid-cols-1 xl:grid-cols-12 gap-6 mt-8">

          {/* Coluna principal */}
          <div className="xl:col-span-8">

            <div hidden={mostrarRedacao}>
            <QuestionCard
              bloqueado={enviando || salvando}
              questao={questao}
              respostaSelecionada={
                respostas[questao.id]
              }
              onSelecionarResposta={
                selecionarResposta
              }
            />

            <ExercisePagination
              enviando={enviando || salvando}
              questaoAtual={questaoAtual}
              totalQuestoes={questoes.length}
              onAnterior={() =>
                irParaQuestao(
                  questaoAtual - 1
                )
              }
              onProximo={() =>
                irParaQuestao(
                  questaoAtual + 1
                )
              }
              respostas={respostas}
              questoes={questoes}
              onIrParaQuestao={
                irParaQuestao
              }
              onFinalizar={
                () => finalizarSimulado()
              }
              incluiRedacao={Boolean(simulado.parameters?.include_essay)}
            />
            </div>
            {simulado.essay && <div hidden={!mostrarRedacao}><EssayEditor key={simulado.essay.id} redacao={simulado.essay} onEnviar={finalizarSimulado} onVoltar={() => setMostrarRedacao(false)} /></div>}
            {mostrarRedacao && !simulado.essay && <p role="alert" className="rounded-xl border border-red-200 bg-white p-5 text-red-700">{simulado.essay_error || "Não foi possível carregar a redação. Recarregue a página."}</p>}

          </div>

          {/* Coluna lateral */}
          <div className="xl:col-span-4 space-y-6">

            {/* Progresso */}
            <ExerciseProgressCard
              totalQuestoes={questoes.length}
              respondidas={respondidas}
            />

            {/* Sessão */}
            <ExerciseSessionCard
              totalQuestoes={questoes.length}
              respondidas={respondidas}
              tempo={tempoFormatado}
            />

            {/* Mapa das questões */}
            <QuestionMapCard
              questoes={questoes}
              questaoAtual={questaoAtual}
              respostas={respostas}
              onIrParaQuestao={
                irParaQuestao
              }
            />

            {/* Informações */}
            <ExerciseInfoCard
              taxaAcerto={taxaAcerto}
              tempo={tempoFormatado}
            />

          </div>

        </section>

      </main>

    </div>
  );
}

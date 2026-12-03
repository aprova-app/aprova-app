import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useSimulado } from "../context/SimuladoContext";

import Sidebar from "../components/Sidebar";
import Header from "../components/Header";
import PageTitle from "../components/PageTitle";

import SubjectSelector from "../components/SubjectSelector";
import QuestionQuantity from "../components/QuestionQuantity";
import DifficultySelector from "../components/DifficultySelector";
import SimulationSummary from "../components/SimulationSummary";

import motivacaoImg from "../assets/motivacao-banner.png";
import { opcoesRedacao } from "../services/essayService";

import {
  buscarSimulado,
  criarSimulado,
  listarDisciplinas,
  listarEdicoes,
  listarExames,
  listarIdiomas,
  listarNiveisDificuldade,
} from "../services/mockExamService";

export default function GerarSimulado() {
  const { setSimulado } = useSimulado();
  const navigate = useNavigate();

  const [disciplinas, setDisciplinas] = useState([]);
  const [quantidade, setQuantidade] = useState(20);
  const [dificuldade, setDificuldade] = useState("");

  const [distribuicao, setDistribuicao] = useState({
  modoDistribuicao: "aleatorio",
  quantidade: 20,
  quantidadesPorMateria: {},
});

  const [filtros, setFiltros] = useState({
    exames: [],
    disciplinas: [],
    idiomas: [],
    niveis: [],
  });

  const [exameId, setExameId] = useState("");
  const [edicoes, setEdicoes] = useState([]);

  const [carregandoFiltros, setCarregandoFiltros] = useState(true);
  const [carregandoEdicoes, setCarregandoEdicoes] = useState(false);

  const [erroFiltros, setErroFiltros] = useState("");
  const [erroEdicoes, setErroEdicoes] = useState("");
  const [erroSimulado, setErroSimulado] = useState("");

  const [criandoSimulado, setCriandoSimulado] = useState(false);
  const [redacaoDisponivel, setRedacaoDisponivel] = useState(false);
  const [incluirRedacao, setIncluirRedacao] = useState(false);
  useEffect(() => {
    let ativo = true;
    opcoesRedacao().then(opcoes => { if (ativo) setRedacaoDisponivel(opcoes.available); }).catch(() => {});
    return () => { ativo = false; };
  }, []);

  useEffect(() => {
    let ativo = true;

    Promise.all([
      listarExames(),
      listarDisciplinas(),
      listarIdiomas(),
      listarNiveisDificuldade(),
    ])
      .then(([exames, disciplinas, idiomas, niveis]) => {
        if (ativo) {
          setFiltros({
            exames,
            disciplinas,
            idiomas,
            niveis,
          });

          setErroFiltros("");
        }
      })
      .catch((error) => {
        if (ativo) {
          setErroFiltros(error.message);
        }
      })
      .finally(() => {
        if (ativo) {
          setCarregandoFiltros(false);
        }
      });

    return () => {
      ativo = false;
    };
  }, []);

  useEffect(() => {
    if (!exameId) return;

    let ativo = true;

    listarEdicoes(exameId)
      .then((resultado) => {
        if (ativo) {
          setEdicoes(resultado);
          setErroEdicoes("");
          setCarregandoEdicoes(false);
        }
      })
      .catch((error) => {
        if (ativo) {
          setErroEdicoes(error.message);
          setCarregandoEdicoes(false);
        }
      });

    return () => {
      ativo = false;
    };
  }, [exameId]);

  const selecionarExame = (event) => {
    setExameId(event.target.value);
    setEdicoes([]);
    setErroEdicoes("");
    setErroSimulado("");
    setCarregandoEdicoes(Boolean(event.target.value));
  };

  const handleGerarSimulado = async () => {
  setErroSimulado("");

  const camposFaltantes = [];

  if (!exameId) {
    camposFaltantes.push("exame");
  }

  if (!disciplinas.length) {
    camposFaltantes.push("matéria");
  }

  if (!dificuldade) {
    camposFaltantes.push("nível de dificuldade");
  }

  if (camposFaltantes.length > 0) {
    setErroSimulado(
      `Selecione: ${camposFaltantes.join(", ")}.`
    );
    return;
  }

  if (!edicoes.length) {
    setErroSimulado(
      "Nenhuma edição disponível para o exame selecionado."
    );
    return;
  }

    const normalizar = (valor) =>
      valor
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "");

    const disciplinasSelecionadas = filtros.disciplinas.filter(
      (item) =>
        disciplinas.some(
          (disciplina) =>
            normalizar(item.name) === normalizar(disciplina)
        )
    );

    const dificuldadeSelecionada = filtros.niveis.find(
      (item) =>
        normalizar(item.name) === normalizar(dificuldade)
    );

    const idiomaGeral = filtros.idiomas.find(
      (item) => item.name === "-"
    );

    if (
      disciplinasSelecionadas.length !== disciplinas.length ||
      !dificuldadeSelecionada ||
      !idiomaGeral
    ) {
      setErroSimulado(
        "Os filtros escolhidos não correspondem aos dados da API."
      );
      return;
    }


    setCriandoSimulado(true);
    setErroSimulado("");
    setSimulado(null);

     const quantidadeFinal =
      distribuicao.modoDistribuicao === "manual"
    ? Object.values(distribuicao.quantidadesPorMateria).reduce(
        (total, valor) => total + Number(valor || 0),
        0
      )
    : quantidade;

    try {
      const criado = await criarSimulado({
        include_essay: incluirRedacao && redacaoDisponivel,
        exam_id: Number(exameId),
        edition_id: Number(edicoes[0].id),
        ...(distribuicao.modoDistribuicao === "manual"
          ? { subject_question_counts: disciplinasSelecionadas.map(item => ({
              subject_id: Number(item.id),
              question_count: Number(distribuicao.quantidadesPorMateria[item.name] ??
                distribuicao.quantidadesPorMateria[disciplinas.find(nome => normalizar(nome) === normalizar(item.name))] ?? 0),
            })) }
          : { subject_ids: disciplinasSelecionadas.map(item => Number(item.id)) }),
        language_id: Number(idiomaGeral.id),
        difficulty_level_id: Number(
          dificuldadeSelecionada.id
        ),
        question_count: quantidadeFinal,
      });

      if (!criado?.id) {
        setErroSimulado(
          criado?.detail ||
            "Não foi possível criar o simulado."
        );
        return;
      }

     const simuladoGerado = await buscarSimulado(criado.id);

setSimulado(simuladoGerado);

navigate(`/exercicios?simulado=${criado.id}`);
    } catch (error) {
      setErroSimulado(
        error instanceof Error
          ? error.message
          : "Não foi possível gerar o simulado."
      );
    } finally {
      setCriandoSimulado(false);
    }
  };

  const total = distribuicao.modoDistribuicao === "manual"
    ? disciplinas.reduce((soma, materia) => soma + Number(distribuicao.quantidadesPorMateria[materia] || 0), 0)
    : quantidade;
  const pronto = Boolean(exameId && edicoes.length && disciplinas.length && dificuldade &&
    !carregandoFiltros && !carregandoEdicoes && !erroFiltros && !erroEdicoes && total >= disciplinas.length && total <= 180);

  return (
    <div className="flex min-h-screen flex-col lg:flex-row bg-brand-bg">
      <Sidebar />
      <main className="min-w-0 flex-1 p-4 sm:p-6 lg:p-8">
        <Header />
        <div className="mx-auto max-w-6xl">
          <PageTitle titulo="Gerar Simulado" descricao="Monte seu próximo treino." />
          <div className="mt-8 grid items-start gap-8 xl:grid-cols-[minmax(0,1fr)_320px]">
            <fieldset disabled={criandoSimulado} className="min-w-0 space-y-8">
              <section className="border-b border-brand-border pb-7">
                <h2 className="mb-4 text-base font-semibold text-brand-text">Exame</h2>
                <label htmlFor="exame-simulado" className="sr-only">Exame</label>
                <select id="exame-simulado" value={exameId} onChange={selecionarExame}
                  disabled={carregandoFiltros || Boolean(erroFiltros)}
                  className="w-full rounded-lg border border-brand-border bg-white px-4 py-3 text-brand-text focus:outline-none focus:ring-2 focus:ring-brand">
                  <option value="">{carregandoFiltros ? "Carregando exames..." : "Selecione um exame"}</option>
                  {filtros.exames.map(exame => <option key={exame.id} value={exame.id}>{exame.name}</option>)}
                </select>
                {carregandoEdicoes && <p role="status" className="mt-2 text-sm text-brand-muted">Carregando edições...</p>}
                {erroFiltros && <p role="alert" className="mt-2 text-sm text-red-700">{erroFiltros}</p>}
                {erroEdicoes && <p role="alert" className="mt-2 text-sm text-red-700">{erroEdicoes}</p>}
              </section>
              <SubjectSelector disciplinas={disciplinas} setDisciplinas={setDisciplinas} />
              <QuestionQuantity quantidade={quantidade} setQuantidade={setQuantidade}
                disciplinas={disciplinas} onDistribuicaoChange={setDistribuicao} />
              <DifficultySelector dificuldade={dificuldade} setDificuldade={setDificuldade} />
              {redacaoDisponivel && <section className="border-t border-brand-border pt-6"><label className="flex items-start gap-3 rounded-xl border border-brand-border bg-white p-4"><input type="checkbox" checked={incluirRedacao} onChange={event => setIncluirRedacao(event.target.checked)} className="mt-1 accent-brand" /><span><strong className="block text-brand-text">Incluir redação</strong><span className="mt-1 block text-sm text-brand-muted">Escreva sobre um tema após as questões. A análise por IA é simples e não equivale à correção oficial do ENEM. Até 100 pontos adicionais.</span></span></label></section>}
            </fieldset>
            <aside className="min-w-0 space-y-5 xl:sticky xl:top-6">
              <SimulationSummary disciplinas={disciplinas} quantidade={quantidade} dificuldade={dificuldade}
                incluiRedacao={incluirRedacao && redacaoDisponivel}
                distribuicao={distribuicao} onGerarSimulado={handleGerarSimulado}
                carregando={criandoSimulado} desabilitado={!pronto} />
              {erroSimulado && <p role="alert" className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">{erroSimulado}</p>}
              <img src={motivacaoImg} alt="Estudante em preparação para a prova" className="hidden w-full rounded-lg object-cover xl:block" />
            </aside>
          </div>
        </div>
      </main>
    </div>
  );
}

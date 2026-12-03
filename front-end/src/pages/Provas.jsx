import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ChevronLeft, ChevronRight, ClipboardCheck, ArrowRight, RotateCcw, LoaderCircle } from "lucide-react";
import { listarHistorico, refazerSimulado } from "../services/mockExamService";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";
import EssayHistory from "../components/EssayHistory";

const nomes = { 1: "Ciências Humanas", 2: "Ciências da Natureza", 3: "Linguagens", 4: "Matemática" };
export default function Provas() {
  const navigate = useNavigate();
  const [refazendo, setRefazendo] = useState(null);
  const [erroRefazer, setErroRefazer] = useState("");
  const requisicaoEmAndamento = useRef(false);
  const [pagina, setPagina] = useState(1);
  const [estado, setEstado] = useState(null);
  const carregando = estado?.pagina !== pagina;
  const dados = carregando ? null : estado.dados;
  const erro = carregando ? "" : estado.erro;
  useEffect(() => {
    let ativo = true;
    listarHistorico(pagina).then(dados => { if (ativo) setEstado({ pagina, dados, erro: "" }); })
      .catch(error => { if (ativo) setEstado({ pagina, dados: null, erro: error.message }); });
    return () => { ativo = false; };
  }, [pagina]);
  async function refazer(id) {
    if (requisicaoEmAndamento.current) return;
    requisicaoEmAndamento.current = true;
    setRefazendo(id);
    setErroRefazer("");
    try {
      const novo = await refazerSimulado(id);
      navigate(`/exercicios?simulado=${novo.id}`);
    } catch (error) {
      setErroRefazer(error.message);
    } finally {
      requisicaoEmAndamento.current = false;
      setRefazendo(null);
    }
  }
  return <div className="flex min-h-screen flex-col lg:flex-row bg-brand-bg">
    <Sidebar />
    <main className="min-w-0 flex-1 p-4 sm:p-6 lg:p-8"><Header />
      <div className="mx-auto max-w-6xl">
        <div className="mt-6 flex flex-wrap items-center justify-between gap-4"><h1 className="text-3xl font-bold text-brand">Provas</h1><Link to="/simulado" className="rounded-lg bg-brand px-4 py-3 text-sm font-semibold text-white">Novo simulado</Link></div>
        <div className="mt-2 flex flex-wrap justify-between gap-3 text-sm"><p className="text-brand-muted">{dados?.count || 0} simulados e práticas salvos</p><Link to="/exercicios" className="text-brand underline">Praticar questões</Link></div>
        {erro && <p role="alert" className="mt-6 text-red-700">{erro}</p>}
        {erroRefazer && <p role="alert" className="mt-6 text-red-700">{erroRefazer}</p>}
        {carregando ? <p role="status" className="mt-8">Carregando provas...</p> : !dados?.results?.length ? <div className="py-16 text-center"><ClipboardCheck className="mx-auto mb-4 text-brand" size={36} /><p>Nenhuma prova registrada.</p><Link to="/simulado" className="mt-4 inline-block text-brand underline">Criar primeiro simulado</Link></div> :
          <div className="mt-8 divide-y divide-brand-border border-y border-brand-border">{dados.results.map(prova => {
            const concluida = prova.status === "COMPLETED";
            return <article key={prova.id} className="flex flex-wrap items-center justify-between gap-5 py-5">
              <div className="min-w-0"><div className="flex flex-wrap items-center gap-3"><h2 className="font-semibold text-brand-text">{prova.parameters.kind === "DAILY_CHALLENGE" ? "Desafio diário" : prova.parameters.kind === "PRACTICE" ? "Prática" : "Simulado"} #{prova.number ?? prova.id}</h2><span className={`text-xs font-medium ${concluida ? "text-green-700" : "text-brand-muted"}`}>{concluida ? "Concluído" : "Não finalizado"}</span></div>
                <p className="mt-2 text-sm text-brand-muted">{(prova.parameters.subject_ids || []).map(id => nomes[id] || "Matéria").join(" · ")}</p>
                <p className="mt-1 text-xs text-brand-muted">{new Date(prova.finished_at || prova.created_at).toLocaleString("pt-BR")} · {prova.question_count} questões</p>
                {prova.essay && <p className="mt-1 text-xs text-brand-muted">Redação: {prova.essay.status === "COMPLETED" ? `${prova.essay.estimated_score}/1000 · +${prova.essay.points} pontos` : prova.essay.status === "DRAFT" ? "rascunho" : "aguardando análise"}</p>}
                {prova.essay_error && <p className="mt-1 text-xs text-red-700">{prova.essay_error}</p>}
                {prova.parameters.retake_of && <p className="mt-1 text-xs text-brand-muted">Nova tentativa da prova #{prova.retake_number ?? prova.parameters.retake_of}</p>}
              </div>
              <div className="flex flex-wrap items-center gap-5 text-sm">{concluida && <><span className="font-semibold text-brand">{Number(prova.score_percentage)}% de acerto</span><span className="text-green-700">+{prova.points} pontos</span></>}
                <Link to={concluida ? `/resultado?simulado=${prova.id}` : `/exercicios?simulado=${prova.id}`} className="flex items-center gap-2 font-semibold text-brand">{concluida ? "Ver correção" : "Resolver"}<ArrowRight size={16} /></Link>
                {concluida && <button type="button" onClick={() => refazer(prova.id)} disabled={refazendo !== null}
                  aria-label={`Refazer prova #${prova.number ?? prova.id}`} title="Refazer em uma nova tentativa"
                  className="flex min-h-10 items-center gap-2 rounded-lg border border-brand-border px-3 py-2 font-semibold text-brand hover:bg-brand-soft disabled:opacity-50">
                  {refazendo === prova.id ? <LoaderCircle size={16} className="animate-spin" /> : <RotateCcw size={16} />}
                  {refazendo === prova.id ? "Criando..." : "Refazer"}
                </button>}
              </div>
            </article>;
          })}</div>}
        {dados?.count > 20 && <div className="mt-6 flex items-center justify-between"><button disabled={pagina === 1 || carregando} onClick={() => setPagina(pagina - 1)} aria-label="Página anterior" title="Página anterior" className="p-3 text-brand disabled:opacity-40"><ChevronLeft size={20} /></button><span className="text-sm">Página {pagina} de {Math.ceil(dados.count / 20)}</span><button disabled={pagina * 20 >= dados.count || carregando} onClick={() => setPagina(pagina + 1)} aria-label="Próxima página" title="Próxima página" className="p-3 text-brand disabled:opacity-40"><ChevronRight size={20} /></button></div>}
      </div>
      <div className="mx-auto max-w-6xl"><EssayHistory /></div>
    </main>
  </div>;
}

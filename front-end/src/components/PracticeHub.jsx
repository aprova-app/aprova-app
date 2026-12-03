import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Target, Shuffle, Play, LoaderCircle, Trophy } from "lucide-react";
import { buscarRecomendacao, criarPratica } from "../services/mockExamService";
import Sidebar from "./Sidebar";
import Header from "./Header";
import EssayStart from "./EssayStart";

const nomes = { "ciencias-humanas": "Ciências Humanas", "ciencias-natureza": "Ciências da Natureza", linguagens: "Linguagens", matematica: "Matemática" };

export default function PracticeHub() {
  const navigate = useNavigate();
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState("");
  const [carregando, setCarregando] = useState(true);
  const [mode, setMode] = useState("random");
  const [quantidade, setQuantidade] = useState(10);
  const [enviando, setEnviando] = useState(false);
  useEffect(() => {
    let ativo = true;
    buscarRecomendacao().then(resultado => {
      if (ativo) { setDados(resultado); setMode(resultado.recommended_subject ? "recommended" : "random"); }
    }).catch(error => { if (ativo) setErro(error.message); })
      .finally(() => { if (ativo) setCarregando(false); });
    return () => { ativo = false; };
  }, []);
  async function iniciar(event) {
    event.preventDefault();
    if (enviando) return;
    setEnviando(true); setErro("");
    try {
      const pratica = await criarPratica(mode, quantidade);
      navigate(`/exercicios?simulado=${pratica.id}`);
    } catch (error) { setErro(error.message); }
    finally { setEnviando(false); }
  }
  const materia = dados?.recommended_subject;
  return <div className="flex min-h-screen flex-col lg:flex-row bg-brand-bg">
    <Sidebar />
    <main className="min-w-0 flex-1 p-4 sm:p-6 lg:p-8"><Header />
      <div className="mx-auto max-w-5xl">
        <div className="mt-6 flex flex-wrap items-center justify-between gap-4"><h1 className="text-3xl font-bold text-brand">Exercícios</h1><span className="flex items-center gap-2 text-sm text-brand"><Trophy size={18} />{dados?.total_points || 0} pontos</span></div>
        <EssayStart />
        {carregando ? <p role="status" className="mt-8">Carregando seu desempenho...</p> : <>
          <section className="mt-8 border-b border-brand-border pb-7">
            <h2 className="mb-3 text-base font-semibold">Prioridade de estudo</h2>
            {materia ? <><p className="text-2xl font-semibold text-brand">{nomes[materia.name] || materia.name}</p><p className="mt-2 text-sm text-brand-muted">{materia.incorrect_answers} erros em {materia.answered_questions} respostas · {materia.error_percentage}% de erro</p></> : <p className="text-brand-muted">{dados?.subjects?.length ? "Nenhum erro registrado até agora." : "Seu primeiro resultado vai ajudar a definir sua prioridade de estudo."}</p>}
          </section>
          <form onSubmit={iniciar} className="mt-7 max-w-2xl space-y-6">
            <fieldset disabled={enviando || Boolean(!dados)}><legend className="mb-3 text-base font-semibold">Treino</legend><div className="grid gap-3 sm:grid-cols-2">
              <label className={`flex items-center gap-3 rounded-lg border p-4 ${mode === "recommended" ? "border-brand bg-brand-soft" : "border-brand-border bg-white"} ${!materia ? "opacity-50" : ""}`}><input type="radio" name="treino" value="recommended" disabled={!materia} checked={mode === "recommended"} onChange={() => setMode("recommended")} className="accent-brand" /><Target size={18} className="text-brand" /><span>Matéria recomendada</span></label>
              <label className={`flex items-center gap-3 rounded-lg border p-4 ${mode === "random" ? "border-brand bg-brand-soft" : "border-brand-border bg-white"}`}><input type="radio" name="treino" value="random" checked={mode === "random"} onChange={() => setMode("random")} className="accent-brand" /><Shuffle size={18} className="text-brand" /><span>Questões aleatórias</span></label>
            </div></fieldset>
            <div className="flex items-center justify-between gap-4"><label htmlFor="quantidade-pratica" className="font-medium">Quantidade de questões</label><input id="quantidade-pratica" type="number" min={1} max={180} required value={quantidade} disabled={enviando} onChange={event => setQuantidade(event.target.value === "" ? "" : Number(event.target.value))} className="h-11 w-24 rounded-lg border border-brand-border bg-white text-center" /></div>
            {erro && <p role="alert" className="text-sm text-red-700">{erro}</p>}
            <button disabled={enviando || !dados || !quantidade} className="flex min-h-12 items-center justify-center gap-2 rounded-lg bg-brand px-6 py-3 font-semibold text-white disabled:opacity-50">{enviando ? <LoaderCircle size={18} className="animate-spin" /> : <Play size={18} />}{enviando ? "Preparando..." : "Iniciar prática"}</button>
          </form>
          <section className="mt-10 border-t border-brand-border pt-6"><div className="mb-4 flex flex-wrap items-center justify-between gap-3"><h2 className="font-semibold">Desempenho por matéria</h2><Link to="/provas" className="text-sm text-brand underline">Ver provas realizadas</Link></div>
            {dados?.subjects?.map(item => <div key={item.subject_id} className="flex justify-between gap-4 border-b border-brand-border py-3 text-sm"><span>{nomes[item.name] || item.name}</span><span>{item.error_percentage}% de erro</span></div>)}
          </section>
        </>}
      </div>
    </main>
  </div>;
}

import { useEffect, useRef, useState } from "react";
import { analisarRedacao, buscarRedacao } from "../services/essayService";

const criterios = { linguagem: "Linguagem", tema: "Tema", argumentacao: "Argumentação", coesao: "Coesão", intervencao: "Intervenção" };
export default function EssayFeedback({ essayId, onAtualizar }) {
  const [redacao, setRedacao] = useState(null);
  const [erro, setErro] = useState("");
  const [ocupado, setOcupado] = useState(false);
  const [agora, setAgora] = useState(() => Date.now());
  const bloqueio = useRef(false);
  const atualizarRef = useRef(onAtualizar);
  useEffect(() => { atualizarRef.current = onAtualizar; }, [onAtualizar]);
  useEffect(() => {
    let ativo = true;
    buscarRedacao(essayId).then(dados => {
      if (ativo) { setRedacao(dados); atualizarRef.current?.(dados); }
    })
      .catch(error => { if (ativo) setErro(error.message); });
    return () => { ativo = false; };
  }, [essayId]);
  useEffect(() => {
    if (!redacao || redacao.status === "COMPLETED") return;
    const intervalo = setInterval(() => setAgora(Date.now()), 1000);
    return () => clearInterval(intervalo);
  }, [redacao]);
  async function analisar() {
    if (bloqueio.current) return;
    bloqueio.current = true; setOcupado(true); setErro("");
    try {
      const resultado = await analisarRedacao(essayId, redacao.status !== "PENDING");
      setRedacao(resultado); atualizarRef.current?.(resultado);
    } catch (error) {
      setErro(error.message);
      try {
        const recente = await buscarRedacao(essayId);
        setRedacao(recente); atualizarRef.current?.(recente);
      } catch { /* Mantem o ultimo estado conhecido. */ }
    } finally { bloqueio.current = false; setOcupado(false); }
  }
  const concluida = redacao?.status === "COMPLETED";
  const espera = redacao?.next_retry_at && new Date(redacao.next_retry_at).getTime() > agora;
  const interrompida = redacao?.status === "ANALYZING" && agora - new Date(redacao.analysis_started_at || redacao.updated_at).getTime() >= 120000;
  const podeAnalisar = redacao && (redacao.status === "PENDING" || redacao.status === "FAILED" || interrompida);
  return <section className="rounded-2xl border border-brand-border bg-white p-5 md:p-8">
    <h2 className="text-xl font-bold text-brand">Redação</h2>
    <p className="mt-2 font-medium text-brand-text">{redacao?.topic?.theme}</p>
    <p className="mt-3 text-sm text-brand-muted">Avaliação automática simplificada. Pode conter erros e não substitui um professor nem uma correção oficial do ENEM.</p>
    {!redacao && !erro && <p role="status" className="mt-4">Carregando redação...</p>}
    {erro && <p role="alert" className="mt-4 text-sm text-red-700">{erro}</p>}
    {concluida ? <>
      <div className="mt-5 flex flex-wrap gap-5"><strong className="text-3xl text-brand">{redacao.estimated_score} / 1000</strong><span className="self-center text-green-700">+{redacao.points} pontos</span></div>
      <p className="mt-4 text-brand-text">{redacao.feedback.summary}</p>
      <p className="mt-3 text-sm text-brand-muted">{redacao.feedback.topic_feedback}</p>
      {redacao.feedback.topic_adherence === "OFF_TOPIC" && <p className="mt-3 font-semibold text-red-700">Fuga total ao tema: nota zerada.</p>}
      <div className="mt-5 divide-y divide-brand-border">{redacao.feedback.criteria.map(item => <div key={item.criterion} className="py-3"><p className="font-semibold">{criterios[item.criterion]} · {item.score}/200</p><p className="mt-1 text-sm text-brand-muted">{item.feedback}</p></div>)}</div>
      <h3 className="mt-5 font-semibold">Pontos positivos</h3><ul className="mt-2 list-disc space-y-1 pl-5 text-sm">{redacao.feedback.strengths.map((item, i) => <li key={i}>{item}</li>)}</ul>
      <h3 className="mt-5 font-semibold">Como melhorar</h3><ul className="mt-2 list-disc space-y-1 pl-5 text-sm">{redacao.feedback.suggestions.map((item, i) => <li key={i}>{item}</li>)}</ul>
    </> : redacao && <>
      <p role="status" className="mt-5 text-brand-muted">{ocupado ? "Analisando seu texto. Aguarde..." : redacao.status === "FAILED" ? "A análise não foi concluída. Seu texto foi preservado." : redacao.status === "ANALYZING" ? "Análise em andamento." : "Texto enviado. A análise ainda não foi realizada."}</p>
      {espera && <p className="mt-2 text-sm text-brand-muted">Nova tentativa após {new Date(redacao.next_retry_at).toLocaleTimeString("pt-BR")}.</p>}
      {redacao.analysis_attempts >= 3 && <p className="mt-2 text-sm text-brand-muted">Limite de tentativas atingido. O texto continua disponível abaixo.</p>}
      {podeAnalisar && <button type="button" disabled={ocupado || espera || (redacao.analysis_attempts >= 3 && !interrompida)} onClick={analisar} className="mt-4 rounded-lg bg-brand px-5 py-3 font-semibold text-white disabled:opacity-50">{ocupado ? "Analisando..." : interrompida ? "Recuperar análise interrompida" : redacao.status === "PENDING" ? "Solicitar análise" : "Tentar análise novamente"}</button>}
    </>}
    {redacao && <details className="mt-6 border-t border-brand-border pt-4"><summary className="cursor-pointer font-semibold text-brand">Ver texto enviado</summary><p className="mt-4 whitespace-pre-wrap break-words text-brand-text">{redacao.text}</p></details>}
  </section>;
}

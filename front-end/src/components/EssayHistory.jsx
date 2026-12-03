import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { listarRedacoes, opcoesRedacao, refazerRedacao } from "../services/essayService";

const estados = { DRAFT: "Rascunho", PENDING: "Aguardando análise", ANALYZING: "Em análise", FAILED: "Análise não concluída", COMPLETED: "Concluída" };
export default function EssayHistory() {
  const navigate = useNavigate();
  const [disponivel, setDisponivel] = useState(false);
  const [estado, setEstado] = useState(null);
  const [offset, setOffset] = useState(0);
  const [ocupado, setOcupado] = useState(false);
  const bloqueio = useRef(false);
  const [erro, setErro] = useState("");
  const [tentativa, setTentativa] = useState(0);
  useEffect(() => {
    let ativo = true;
    opcoesRedacao().then(async opcoes => {
      if (!ativo) return;
      setDisponivel(opcoes.available);
      setErro("");
      if (!opcoes.available) return;
      const dados = await listarRedacoes(offset);
      if (ativo) setEstado({ offset, tentativa, dados });
    }).catch(error => { if (ativo) setErro(error.message); });
    return () => { ativo = false; };
  }, [offset, tentativa]);
  async function refazer(id) {
    if (bloqueio.current) return;
    bloqueio.current = true; setOcupado(true); setErro("");
    try { const nova = await refazerRedacao(id); navigate(`/redacao?id=${nova.id}`); }
    catch (error) { setErro(error.message); }
    finally { bloqueio.current = false; setOcupado(false); }
  }
  if (!disponivel && !erro) return null;
  const dados = estado?.offset === offset && estado?.tentativa === tentativa ? estado.dados : null;
  return <section className="mt-10 border-t border-brand-border pt-6"><h2 className="text-xl font-bold text-brand">Redações salvas</h2>
    {erro && <div className="mt-3"><p role="alert" className="text-sm text-red-700">{erro}</p><button type="button" onClick={() => setTentativa(atual => atual + 1)} className="mt-2 text-sm font-semibold text-brand underline">Tentar carregar redações novamente</button></div>}
    {!dados && !erro && <p role="status" className="mt-4">Carregando redações...</p>}
    {dados?.results?.length === 0 && <p className="mt-4 text-sm text-brand-muted">Nenhuma redação registrada. Comece uma em Exercícios ou inclua no próximo simulado.</p>}
    <div className="mt-4 divide-y divide-brand-border">{dados?.results?.map(redacao => <article key={redacao.id} className="flex flex-wrap items-center justify-between gap-4 py-5"><div><h3 className="font-semibold">Redação #{redacao.id}</h3><p className="mt-1 text-sm text-brand-muted">{estados[redacao.status]}{redacao.mock_exam_id ? ` · Simulado associado` : " · Avulsa"}</p>{redacao.previous_attempt_id && <p className="mt-1 text-xs text-brand-muted">Nova tentativa da redação #{redacao.previous_attempt_id}</p>}</div><div className="flex flex-wrap items-center gap-4 text-sm">{redacao.status === "COMPLETED" && <span className="font-semibold text-brand">{redacao.estimated_score}/1000 · +{redacao.points} pontos</span>}<Link className="font-semibold text-brand underline" to={redacao.status === "DRAFT" && redacao.mock_exam_id ? `/exercicios?simulado=${redacao.mock_exam_id}` : `/redacao?id=${redacao.id}`}>{redacao.status === "DRAFT" ? "Continuar" : "Ver redação"}</Link>{redacao.status === "COMPLETED" && !redacao.mock_exam_id && <button type="button" disabled={ocupado} onClick={() => refazer(redacao.id)} className="rounded-lg border border-brand-border px-3 py-2 text-brand disabled:opacity-50">Refazer redação</button>}</div></article>)}</div>
    {dados?.count > 20 && <div className="mt-4 flex items-center justify-between"><button disabled={offset === 0} onClick={() => setOffset(offset - 20)} className="text-brand disabled:opacity-40">Anterior</button><span className="text-sm">Página {offset / 20 + 1}</span><button disabled={!dados.next} onClick={() => setOffset(offset + 20)} className="text-brand disabled:opacity-40">Próxima</button></div>}
  </section>;
}

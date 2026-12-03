import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { criarRedacao, opcoesRedacao } from "../services/essayService";

export default function EssayStart() {
  const navigate = useNavigate();
  const [disponivel, setDisponivel] = useState(false);
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState("");
  const bloqueio = useRef(false);
  useEffect(() => {
    let ativo = true;
    opcoesRedacao().then(dados => { if (ativo) setDisponivel(dados.available); }).catch(() => {});
    return () => { ativo = false; };
  }, []);
  async function iniciar() {
    if (bloqueio.current) return;
    bloqueio.current = true; setOcupado(true); setErro("");
    try { const criada = await criarRedacao(); navigate(`/redacao?id=${criada.id}`); }
    catch (error) { setErro(error.message); }
    finally { bloqueio.current = false; setOcupado(false); }
  }
  if (!disponivel) return null;
  return <section className="mt-8 rounded-2xl border border-brand-border bg-white p-6"><h2 className="text-xl font-semibold text-brand">Praticar redação</h2><p className="mt-2 max-w-2xl text-sm text-brand-muted">Receba um tema e escreva no seu ritmo. Salve um rascunho ou envie para uma verificação simples por IA, com nota estimada e sugestões de melhoria.</p><button type="button" disabled={ocupado} onClick={iniciar} className="mt-4 rounded-lg bg-brand px-5 py-3 font-semibold text-white disabled:opacity-50">{ocupado ? "Preparando tema..." : "Começar redação"}</button>{erro && <p role="alert" className="mt-3 text-sm text-red-700">{erro}</p>}</section>;
}

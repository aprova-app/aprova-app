import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { buscarRedacao } from "../services/essayService";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";
import EssayEditor from "../components/EssayEditor";
import EssayFeedback from "../components/EssayFeedback";

export default function Redacao() {
  const [params] = useSearchParams();
  return <RedacaoDetalhe key={params.get("id") || "ausente"} id={params.get("id")} />;
}

function RedacaoDetalhe({ id }) {
  const navigate = useNavigate();
  const [redacao, setRedacao] = useState(null);
  const [erro, setErro] = useState("");
  useEffect(() => {
    if (!id) return;
    let ativo = true;
    buscarRedacao(id).then(dados => { if (ativo) setRedacao(dados); })
      .catch(error => { if (ativo) setErro(error.message); });
    return () => { ativo = false; };
  }, [id]);
  return <div className="flex min-h-screen flex-col lg:flex-row bg-brand-bg"><Sidebar /><main className="min-w-0 flex-1 p-4 sm:p-6 lg:p-8"><Header />
    <div className="mx-auto mt-6 max-w-4xl"><div className="mb-6 flex items-center justify-between gap-4"><h1 className="text-3xl font-bold text-brand">Redação</h1><Link to="/provas" className="text-sm text-brand underline">Minhas provas</Link></div>
      {erro && <p role="alert" className="text-red-700">{erro}</p>}
      {!id && <p>Selecione uma redação em Exercícios ou Provas.</p>}
      {id && !redacao && !erro && <p role="status">Carregando redação...</p>}
      {redacao && (redacao.status === "DRAFT" ? redacao.mock_exam_id ? <button onClick={() => navigate(`/exercicios?simulado=${redacao.mock_exam_id}`)} className="text-brand underline">Continuar o simulado com redação</button> : <EssayEditor redacao={redacao} onEnviado={setRedacao} /> : <EssayFeedback essayId={redacao.id} />)}
    </div>
  </main></div>;
}

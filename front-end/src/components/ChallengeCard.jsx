import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CheckCircle, LoaderCircle, Zap } from "lucide-react";
import Card from "./Card";
import Button from "./Button";
import { buscarDesafioDiario, iniciarDesafioDiario } from "../services/mockExamService";

export default function ChallengeCard({ userId }) {
  const navigate = useNavigate();
  const [desafio, setDesafio] = useState(null);
  const [carregando, setCarregando] = useState(true);
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState("");
  const requisicaoEmAndamento = useRef(false);

  useEffect(() => {
    if (!userId) return;
    let ativo = true;
    async function carregar() {
      try {
        const dados = await buscarDesafioDiario();
        if (ativo) { setDesafio(dados); setErro(""); }
      } catch (error) {
        if (ativo) setErro(error.message);
      } finally {
        if (ativo) setCarregando(false);
      }
    }
    carregar();
    window.addEventListener("focus", carregar);
    const intervalo = window.setInterval(carregar, 60000);
    return () => {
      ativo = false;
      window.removeEventListener("focus", carregar);
      window.clearInterval(intervalo);
    };
  }, [userId]);

  async function iniciar() {
    if (requisicaoEmAndamento.current) return;
    requisicaoEmAndamento.current = true;
    setEnviando(true);
    setErro("");
    try {
      // Consulta o desafio correto mesmo se o dia mudou com o painel aberto.
      const dados = await iniciarDesafioDiario();
      setDesafio(dados);
      navigate(`/${dados.status === "COMPLETED" ? "resultado" : "exercicios"}?simulado=${dados.id}`);
    } catch (error) {
      setErro(error.message);
    } finally {
      requisicaoEmAndamento.current = false;
      setEnviando(false);
    }
  }

  const concluido = desafio?.status === "COMPLETED";
  const emAndamento = desafio?.status === "IN_PROGRESS";
  const Icone = concluido ? CheckCircle : Zap;

  return (
    <Card className="h-full flex flex-col">
      <div className="flex items-start justify-between gap-4">
        <h2 className="text-2xl font-bold text-brand">Desafio diário</h2>
        <div className="w-12 h-12 shrink-0 rounded-lg bg-brand-soft flex items-center justify-center">
          <Icone size={26} className={concluido ? "text-green-600" : "text-yellow-500"} aria-hidden="true" />
        </div>
      </div>
      <p className="text-brand-muted mt-3">5 questões · 50 pontos ao concluir</p>
      <div className="mt-6 mb-6 min-h-12" aria-live="polite">
        {carregando ? (
          <p className="text-brand-muted" role="status">Carregando desafio...</p>
        ) : desafio && (
          <>
            <p className="font-semibold text-brand-text">
              {concluido ? "Concluído hoje" : emAndamento ? "Desafio em andamento" : "Seu desafio de hoje está disponível"}
            </p>
            {concluido && <p className="text-green-700 mt-1">+{desafio.points} pontos conquistados</p>}
          </>
        )}
        {erro && <p role="alert" className="text-red-700 mt-2">{erro}</p>}
      </div>
      <Button className="w-full mt-auto flex items-center justify-center gap-2" disabled={carregando || enviando || !userId} onClick={iniciar}>
        {enviando && <LoaderCircle size={18} className="animate-spin" aria-hidden="true" />}
        {enviando ? "Aguarde..." : erro ? "Tentar novamente" : concluido ? "Ver resultado" : emAndamento ? "Continuar desafio" : "Começar desafio"}
      </Button>
    </Card>
  );
}

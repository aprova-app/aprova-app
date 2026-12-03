import { Trophy } from "lucide-react";
import StatCard from "./StatCard";

export default function RankingCard({ pontos = null, erroPontos = false }) {
  return (
    <StatCard
      titulo="Pontuação"
      valor={erroPontos ? "--" : pontos === null ? "..." : pontos.toLocaleString("pt-BR")}
      descricao={erroPontos ? "Não foi possível carregar seus pontos." : "Pontos acumulados"}
      icon={
        <div className="w-12 h-12 rounded-2xl bg-yellow-100 flex items-center justify-center">
          <Trophy className="text-yellow-500" size={24} />
        </div>
      }
    />
  );
}

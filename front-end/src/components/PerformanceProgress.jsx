import { Link } from "react-router-dom";
import { TrendingUp } from "lucide-react";
import Card from "./Card";

export default function PerformanceProgress({ atividades = [], carregando = false, erro = false }) {
  const provas = atividades.slice(0, 10).reverse();
  return <section aria-label="Evolução do desempenho">
    <Card className="min-w-0">
      <div className="mb-2 flex items-center gap-3"><TrendingUp className="shrink-0 text-brand" size={24} /><h2 className="text-2xl font-bold text-brand">Evolução do desempenho</h2></div>
      <p className="mb-5 text-sm text-brand-muted">Até 10 conclusões, da mais antiga para a mais recente.</p>
      {carregando ? <p role="status" className="text-brand-muted">Carregando evolução...</p>
        : erro ? <p className="text-brand-muted">Não foi possível carregar a evolução.</p>
          : !provas.length ? <p className="text-brand-muted">Seus resultados aparecerão após a primeira conclusão.</p>
            : <ol className="grid gap-4 sm:grid-cols-2">
              {provas.map(prova => <li key={prova.id} className="min-w-0 rounded-2xl border border-brand-border bg-white p-4">
                <div className="flex items-center justify-between gap-2">
                  <Link to={`/resultado?simulado=${prova.id}`} className="min-h-10 content-center font-semibold text-brand hover:underline">Prova #{prova.number ?? prova.id}</Link>
                  <strong className="text-brand">{Number(prova.accuracy_percentage).toLocaleString("pt-BR", { maximumFractionDigits: 2 })}%</strong>
                </div>
                <div role="meter" aria-label={`Aproveitamento da prova #${prova.number ?? prova.id}`} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Number(prova.accuracy_percentage)}
                  className="mt-2 h-2 overflow-hidden rounded-full bg-brand-soft">
                  <div className="h-full rounded-full bg-brand" style={{ width: `${Math.max(0, Math.min(100, Number(prova.accuracy_percentage)))}%` }} />
                </div>
                <p className="mt-2 text-sm text-brand-muted">{prova.correct_answers} de {prova.question_count} questões corretas</p>
              </li>)}
            </ol>}
    </Card>
  </section>;
}

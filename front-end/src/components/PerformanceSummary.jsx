import { CheckCircle, XCircle, ClipboardCheck, Target } from "lucide-react";
import Card from "./Card";

export default function PerformanceSummary({ dados, carregando = false, erro = false, className = "" }) {
  const numero = campo => carregando ? "..." : erro || !dados ? "--" : Number(dados[campo]).toLocaleString("pt-BR");
  const indicadores = [
    { titulo: "Provas concluídas", valor: numero("completed_exams"), Icone: ClipboardCheck },
    { titulo: "Acertos", valor: numero("correct_answers"), Icone: CheckCircle },
    { titulo: "Erros", valor: numero("incorrect_answers"), Icone: XCircle },
    { titulo: "Taxa geral de acertos", valor: carregando ? "..." : erro || !dados ? "--" : `${Number(dados.accuracy_percentage).toLocaleString("pt-BR", { maximumFractionDigits: 2 })}%`, Icone: Target },
  ];
  return <section aria-label="Resumo do desempenho" aria-busy={carregando} className={`min-w-0 ${className}`}>
    <Card className="bg-white p-5 sm:p-6">
      <div className="mb-5 flex items-center gap-3">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-soft text-brand"><Target size={20} aria-hidden="true" /></div>
        <div><h2 className="text-xl font-bold text-brand">Seu desempenho</h2>
          <p className="mt-1 text-xs leading-5 text-brand-muted">Somente provas finalizadas</p></div>
      </div>
      <div className="grid grid-cols-2 gap-3">
        {indicadores.map(({ titulo, valor, Icone }) => <div key={titulo} className="min-w-0 rounded-2xl border border-brand-border bg-brand-bg p-3 sm:p-4">
          <div className="flex flex-col items-start gap-2">
            <Icone size={18} className="shrink-0 text-brand" aria-hidden="true" />
            <h3 className="min-h-10 break-words text-xs font-medium leading-5 text-brand-muted">{titulo}</h3>
          </div>
          <p className="mt-1 break-words text-2xl font-bold leading-tight text-brand">{valor}</p>
        </div>)}
      </div>
      {!carregando && !erro && dados && <p className="mt-4 border-t border-brand-border pt-3 text-xs leading-5 text-brand-muted">{dados.answered_questions} questões respondidas</p>}
    </Card>
  </section>;
}

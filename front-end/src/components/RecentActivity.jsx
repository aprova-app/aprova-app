import { Link } from "react-router-dom";
import { ArrowRight, CheckCircle, ClipboardCheck } from "lucide-react";
import Card from "./Card";

const nomes = { MOCK_EXAM: "Simulado", PRACTICE: "Prática", DAILY_CHALLENGE: "Desafio diário" };
const percentual = valor => Number(valor).toLocaleString("pt-BR", { maximumFractionDigits: 2 });

export default function RecentActivity({ atividades = [], carregando = false, erro = false }) {
  return (
    <section aria-label="Atividades recentes">
      <Card className="h-full min-w-0">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-2xl font-bold text-brand">Atividades recentes</h2>
          <Link to="/provas" className="inline-flex min-h-10 items-center gap-2 text-sm font-semibold text-brand hover:underline">
            Ver histórico completo <ArrowRight size={16} />
          </Link>
        </div>
        {carregando ? <p role="status" className="text-brand-muted">Carregando atividades...</p>
          : erro ? <p className="text-brand-muted">Não foi possível carregar as atividades recentes.</p>
            : !atividades.length ? <div className="py-6 text-center">
              <ClipboardCheck className="mx-auto mb-3 text-brand" size={32} />
              <p className="font-semibold text-brand-text">Nenhuma prova concluída ainda.</p>
              <p className="mt-2 text-sm text-brand-muted">Finalize um simulado para acompanhar seus resultados aqui.</p>
              <Link to="/simulado" className="mt-4 inline-block font-semibold text-brand hover:underline">Criar primeiro simulado</Link>
            </div> : <ol className="divide-y divide-brand-border">
              {atividades.slice(0, 5).map(atividade => <li key={atividade.id} className="flex min-w-0 items-start gap-3 py-4 first:pt-0 last:pb-0">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-green-100">
                  <CheckCircle className="text-green-600" size={20} />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
                    <h3 className="font-semibold text-brand-text">{nomes[atividade.kind] || "Simulado"} #{atividade.number ?? atividade.id}</h3>
                    <span className="font-semibold text-brand">{percentual(atividade.accuracy_percentage)}% de acerto</span>
                  </div>
                  <p className="mt-1 text-sm text-brand-muted">{atividade.correct_answers} acertos · {atividade.incorrect_answers} erros · {atividade.question_count} questões</p>
                  <time dateTime={atividade.finished_at} className="mt-1 block text-sm text-brand-muted">
                    {new Date(atividade.finished_at).toLocaleString("pt-BR")}
                  </time>
                  {atividade.retake_of && <p className="mt-1 text-sm text-brand-muted">Nova tentativa da prova #{atividade.retake_number ?? atividade.retake_of}</p>}
                  <Link to={`/resultado?simulado=${atividade.id}`} className="mt-2 inline-flex min-h-10 items-center gap-2 text-sm font-semibold text-brand hover:underline">
                    Ver resultado da prova #{atividade.number ?? atividade.id} <ArrowRight size={16} />
                  </Link>
                </div>
              </li>)}
            </ol>}
      </Card>
    </section>
  );
}

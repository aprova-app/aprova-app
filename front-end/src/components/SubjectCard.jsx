import Card from "./Card";

export default function SubjectCard({
  titulo,
  porcentagem,
  corIcone,
  icone,
  carregando = false,
  erro = false,
  respondidas = 0,
}) {
  return (
    <Card className="min-w-0 h-full min-h-56 px-3 py-4 flex flex-col items-center justify-center text-center">

      <div
        className="w-12 h-12 shrink-0 rounded-lg flex items-center justify-center mb-3"
        style={{
          backgroundColor: `${corIcone}20`,
          color: corIcone,
        }}
      >
        {icone}
      </div>

      <h3 className="min-h-12 flex items-center justify-center text-brand-text font-semibold text-sm break-words">
        {titulo}
      </h3>

      <p className="text-3xl font-bold text-brand mt-2" aria-live="polite">
        {carregando ? "..." : erro || !respondidas ? "--" : `${porcentagem.toLocaleString("pt-BR", { maximumFractionDigits: 2 })}%`}
      </p>

      <span className="mt-2 text-sm text-brand-muted">
        {carregando ? "Carregando" : erro ? "Indisponível" : !respondidas ? "Sem respostas" : "de acerto"}
      </span>

    </Card>
  );
}

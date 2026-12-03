import Card from "./Card";

export default function ExerciseProgressCard({
  totalQuestoes = 0,
  respondidas = 0,
}) {
  const percentual =
    totalQuestoes > 0
      ? Math.round((respondidas / totalQuestoes) * 100)
      : 0;

  return (
    <Card>
      <div className="flex justify-between items-center mb-3">
        <h3 className="text-sm font-semibold text-brand-text">
          Progresso
        </h3>

        <span className="text-sm font-semibold text-brand">
          {respondidas} / {totalQuestoes} pts
        </span>
      </div>

      <div className="w-full h-2 bg-gray-200 rounded-full overflow-hidden">
        <div
          className="h-full bg-brand rounded-full transition-all duration-300"
          style={{ width: `${percentual}%` }}
        />
      </div>

      <p className="text-xs text-brand-muted mt-2 text-right">
        {percentual}% concluído
      </p>
    </Card>
  );
}
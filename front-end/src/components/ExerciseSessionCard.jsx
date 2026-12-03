import Card from "./Card";

export default function ExerciseSessionCard({
  totalQuestoes = 0,
  respondidas = 0,
  tempo = "00:00",
}) {
  const restantes = Math.max(
    totalQuestoes - respondidas,
    0
  );

  return (
    <Card>
      <h3 className="text-sm font-semibold text-brand-text mb-5">
        SESSÃO
      </h3>

      <div className="space-y-4">

        <div className="flex justify-between">
          <span className="text-brand-muted">
            Questões Respondidas
          </span>

          <strong className="text-brand-text">
            {respondidas}
          </strong>
        </div>

        <div className="flex justify-between">
          <span className="text-brand-muted">
            Questões Restantes
          </span>

          <strong className="text-brand-text">
            {restantes}
          </strong>
        </div>

        <div className="flex justify-between">
          <span className="text-brand-muted">
            Tempo
          </span>

          <strong className="text-brand-text">
            {tempo}
          </strong>
        </div>

      </div>
    </Card>
  );
}
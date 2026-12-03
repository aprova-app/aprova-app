import Card from "./Card";

export default function ExerciseInfoCard({
  taxaAcerto = null,
  tempo = "00:00",
}) {
  return (
    <Card>
      <h3 className="text-sm font-semibold text-brand-text mb-5">
        SESSÃO
      </h3>

      <div className="grid grid-cols-2 gap-4">

        <div className="bg-brand-soft rounded-xl p-4 text-center">
          <p className="text-xs text-brand-muted">
            Taxa de Acerto
          </p>

          <h2 className="text-2xl font-bold text-brand mt-2">
            {taxaAcerto !== null
              ? `${taxaAcerto}%`
              : "--"}
          </h2>
        </div>

        <div className="bg-red-50 rounded-xl p-4 text-center">
          <p className="text-xs text-brand-muted">
            Tempo
          </p>

          <h2 className="text-2xl font-bold text-red-500 mt-2">
            {tempo}
          </h2>
        </div>

      </div>
    </Card>
  );
}
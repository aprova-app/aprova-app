import Card from "./Card";

export default function QuestionMapCard({
  questoes = [],
  questaoAtual = 0,
  respostas = {},
  onIrParaQuestao,
}) {
  return (
    <Card>
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-sm font-semibold text-brand-text">
          Question Map
        </h3>

        <span className="text-xs text-brand-muted">
          Questões
        </span>
      </div>

      <div className="grid grid-cols-5 gap-2">
        {questoes.map((questao, indice) => {
          const respondida =
            respostas[questao.id] !== undefined;

          const atual = indice === questaoAtual;

          return (
            <button
              key={questao.id}
              type="button"
              onClick={() => onIrParaQuestao(indice)}
              className={`w-9 h-9 rounded-lg border font-semibold transition ${
                atual
                  ? "bg-[#005CB9] text-white border-[#005CB9]"
                  : respondida
                  ? "bg-green-100 text-green-700 border-green-300"
                  : "bg-white text-brand-text border-brand-border hover:bg-brand-soft hover:border-brand"
              }`}
            >
              {indice + 1}
            </button>
          );
        })}
      </div>
    </Card>
  );
}
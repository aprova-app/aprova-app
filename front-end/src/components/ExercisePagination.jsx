import Card from "./Card";
import {
  ChevronLeft,
  ChevronRight,
  CheckCircle,
} from "lucide-react";

export default function ExercisePagination({
  questaoAtual = 0,
  totalQuestoes = 0,
  onAnterior,
  onProximo,
  respostas = {},
  questoes = [],
  onIrParaQuestao,
  onFinalizar,
  enviando = false,
  incluiRedacao = false,
}) {
  const todasRespondidas =
    questoes.length > 0 &&
    Object.keys(respostas).length === questoes.length;

  return (
    <Card className="mt-6">

      <div className="grid grid-cols-2 items-center gap-3 lg:grid-cols-[auto_minmax(0,1fr)_auto]">

        {/* Anterior */}
        <button
          type="button"
          onClick={onAnterior}
          disabled={questaoAtual === 0 || enviando}
          className="flex min-h-11 items-center gap-2 text-gray-500 hover:text-[#005CB9] disabled:opacity-40 disabled:cursor-not-allowed"
        >
          <ChevronLeft size={18} />
          Anterior
        </button>

        {/* Números */}
        <div className="col-span-2 row-start-2 flex flex-wrap items-center justify-center gap-2 lg:col-span-1 lg:col-start-2 lg:row-start-1">

          {questoes.map((questao, indice) => {
            const respondida =
              respostas[questao.id] !== undefined;

            const atual =
              indice === questaoAtual;

            return (
              <button
                key={questao.id}
                type="button"
                disabled={enviando}
                onClick={() =>
                  onIrParaQuestao(indice)
                }
                className={`h-11 w-11 rounded-lg lg:h-9 lg:w-9 border font-semibold transition ${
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

        {/* Próximo */}
        <button
          type="button"
          onClick={onProximo}
          disabled={
            questaoAtual === totalQuestoes - 1 || enviando ||
            respostas[questoes[questaoAtual]?.id] === undefined
          }
          className="flex min-h-11 items-center gap-2 justify-self-end text-[#005CB9] hover:text-blue-700 disabled:opacity-40 disabled:cursor-not-allowed"
        >
          Próximo
          <ChevronRight size={18} />
        </button>

      </div>

      <div className="text-center mt-4 text-sm text-brand-muted">
        Questão {questaoAtual + 1} de {totalQuestoes}
      </div>

      {/* Finalizar */}
      <div className="mt-5 pt-5 border-t border-brand-border">

        <button
          type="button"
          onClick={onFinalizar}
          disabled={!todasRespondidas || enviando}
          className="w-full flex items-center justify-center gap-2 rounded-xl bg-[#005CB9] px-5 py-3 font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-40"
        >
          <CheckCircle size={18} />
          {incluiRedacao ? "Continuar para redação" : "Finalizar Simulado"}
        </button>

        {!todasRespondidas && (
          <p className="text-center text-xs text-brand-muted mt-2">
            Responda todas as questões para finalizar.
          </p>
        )}

      </div>

    </Card>
  );
}

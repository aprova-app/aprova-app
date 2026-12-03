import { PlayCircle, LoaderCircle } from "lucide-react";

const nomes = {
  "ciencias-humanas": "Ciências Humanas",
  "ciencias-natureza": "Ciências da Natureza",
  linguagens: "Linguagens",
  matematica: "Matemática",
};

export default function SimulationSummary({
  disciplinas = [], quantidade, dificuldade, distribuicao, onGerarSimulado,
  carregando = false, desabilitado = false,
  incluiRedacao = false,
}) {
  const manual = distribuicao?.modoDistribuicao === "manual";
  const total = manual ? disciplinas.reduce((soma, materia) =>
    soma + Number(distribuicao.quantidadesPorMateria[materia] || 0), 0) : quantidade;
  return (
    <div className="rounded-lg bg-brand p-6 text-white">
      <h2 className="text-lg font-semibold">Seu simulado</h2>
      <div className="my-6 flex items-baseline gap-2"><strong className="text-4xl">{total}</strong><span className="text-sm text-white/80">questões</span></div>
      {incluiRedacao && <p className="mb-5 text-sm text-white/90">+ redação após as questões</p>}
      <dl className="space-y-3 text-sm">
        <div className="flex justify-between gap-4"><dt className="text-white/80">Dificuldade</dt><dd className="font-medium">{dificuldade || "Não selecionada"}</dd></div>
        <div className="flex justify-between gap-4"><dt className="text-white/80">Distribuição</dt><dd className="font-medium">{manual ? "Por matéria" : "Aleatória"}</dd></div>
      </dl>
      <div className="my-5 border-t border-white/20 pt-4">
        {disciplinas.length ? <ul className="space-y-2 text-sm">{disciplinas.map(materia => <li key={materia} className="flex justify-between gap-3"><span>{nomes[materia] || materia}</span>{manual && <strong>{distribuicao.quantidadesPorMateria[materia] || 0}</strong>}</li>)}</ul> : <p className="text-sm text-white/80">Nenhuma matéria selecionada</p>}
      </div>
      <button type="button" onClick={onGerarSimulado} disabled={carregando || desabilitado}
        className="flex min-h-12 w-full items-center justify-center gap-2 rounded-lg bg-white px-4 py-3 font-semibold text-brand transition hover:bg-blue-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-white disabled:cursor-not-allowed disabled:opacity-60">
        {carregando ? <LoaderCircle size={18} className="animate-spin" /> : <PlayCircle size={18} />}
        {carregando ? "Gerando..." : "Gerar simulado"}
      </button>
    </div>
  );
}

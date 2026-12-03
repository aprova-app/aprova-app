import { useEffect, useMemo, useState } from "react";
import { Minus, Plus } from "lucide-react";

export default function QuestionQuantity({
  quantidade,
  setQuantidade,
  disciplinas = [],
  onDistribuicaoChange,
}) {
  const [modoDistribuicao, setModoDistribuicao] =
    useState("aleatorio");

  const [valoresPorMateria, setQuantidadesPorMateria] =
    useState({});
  const quantidadesPorMateria = useMemo(
    () => Object.fromEntries(disciplinas.map(materia => [materia, valoresPorMateria[materia] ?? 1])),
    [disciplinas, valoresPorMateria],
  );

  const distribuirQuantidade = (total, materias) => {
    if (!materias.length) {
      return {};
    }

    const quantidadeBase = Math.floor(
      total / materias.length
    );

    const resto = total % materias.length;

    const resultado = {};

    materias.forEach((materia, index) => {
      resultado[materia] =
        quantidadeBase + (index < resto ? 1 : 0);
    });

    return resultado;
  };

  const alterarModo = modo => {
    if (modo === "manual") {
      setQuantidadesPorMateria(distribuirQuantidade(quantidade, disciplinas));
    }
    setModoDistribuicao(modo);
  };

  useEffect(() => {
    if (!onDistribuicaoChange) {
      return;
    }

    const dados = {
      modoDistribuicao,
      quantidade,
      quantidadesPorMateria:
        modoDistribuicao === "manual"
          ? quantidadesPorMateria
          : {},
    };

    onDistribuicaoChange(dados);
  }, [
    modoDistribuicao,
    quantidade,
    quantidadesPorMateria,
    onDistribuicaoChange,
  ]);

  const alterarQuantidade = (valor) => {
    const novaQuantidade = Math.max(
      5,
      Math.min(100, valor)
    );

    setQuantidade(novaQuantidade);
  };

  const alterarQuantidadeMateria = (
    materia,
    valor
  ) => {
    setQuantidadesPorMateria((atual) => {
      const quantidadeAtual =
        atual[materia] ?? 1;

      const novaQuantidade = Math.max(
        1,
        Math.min(100, quantidadeAtual + valor)
      );

      return {
        ...atual,
        [materia]: novaQuantidade,
      };
    });
  };

  const totalManual = Object.values(
    quantidadesPorMateria
  ).reduce(
    (total, valor) => total + Number(valor || 0),
    0
  );


  const nomes = {
    "ciencias-humanas": "Ciências Humanas",
    "ciencias-natureza": "Ciências da Natureza",
    linguagens: "Linguagens",
    matematica: "Matemática",
  };
  const botao = "flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-brand-border bg-white text-brand hover:bg-brand-soft disabled:opacity-40";
  return (
    <section className="border-b border-brand-border pb-7">
      <h2 className="mb-4 text-base font-semibold text-brand-text">Quantidade de questões</h2>
      <div className="mb-5 grid grid-cols-2 gap-2" role="radiogroup" aria-label="Distribuição de questões">
        {[["aleatorio", "Total aleatório"], ["manual", "Por matéria"]].map(([modo, label]) => (
          <label key={modo} className={`flex min-h-12 cursor-pointer items-center justify-center gap-2 rounded-lg border px-3 py-2 text-sm font-medium ${modoDistribuicao === modo ? "border-brand bg-brand-soft text-brand" : "border-brand-border bg-white text-brand-text"}`}>
            <input type="radio" name="modo-distribuicao" value={modo} checked={modoDistribuicao === modo}
              onChange={() => alterarModo(modo)} className="accent-brand" />
            {label}
          </label>
        ))}
      </div>
      {modoDistribuicao === "aleatorio" ? (
        <div className="flex items-center justify-between gap-4">
          <label htmlFor="quantidade-total" className="text-sm text-brand-muted">Total de questões</label>
          <div className="flex items-center gap-2">
            <button type="button" aria-label="Diminuir total" title="Diminuir total" onClick={() => alterarQuantidade(quantidade - 5)} disabled={quantidade <= 5} className={botao}><Minus size={16} /></button>
            <input id="quantidade-total" type="number" min={5} max={100} value={quantidade}
              onChange={event => alterarQuantidade(Number(event.target.value))}
              className="h-10 w-16 rounded-lg border border-brand-border bg-white text-center font-semibold text-brand focus:outline-none focus:ring-2 focus:ring-brand" />
            <button type="button" aria-label="Aumentar total" title="Aumentar total" onClick={() => alterarQuantidade(quantidade + 5)} disabled={quantidade >= 100} className={botao}><Plus size={16} /></button>
          </div>
        </div>
      ) : (
        <div>
          {!disciplinas.length && <p className="text-sm text-brand-muted">Nenhuma matéria selecionada.</p>}
          <div className="divide-y divide-brand-border">
            {disciplinas.map(materia => (
              <div key={materia} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <label htmlFor={`quantidade-${materia}`} className="text-sm font-medium text-brand-text">{nomes[materia] || materia}</label>
                <div className="flex items-center gap-2">
                  <button type="button" aria-label={`Diminuir ${nomes[materia]}`} title="Diminuir" onClick={() => alterarQuantidadeMateria(materia, -1)} disabled={(quantidadesPorMateria[materia] ?? 1) <= 1} className={botao}><Minus size={16} /></button>
                  <input id={`quantidade-${materia}`} type="number" min={1} max={100} value={quantidadesPorMateria[materia] ?? 1}
                    onChange={event => setQuantidadesPorMateria(atual => ({ ...atual, [materia]: Math.max(1, Math.min(100, Number(event.target.value) || 1)) }))}
                    className="h-10 w-16 rounded-lg border border-brand-border bg-white text-center font-semibold text-brand focus:outline-none focus:ring-2 focus:ring-brand" />
                  <button type="button" aria-label={`Aumentar ${nomes[materia]}`} title="Aumentar" onClick={() => alterarQuantidadeMateria(materia, 1)} disabled={(quantidadesPorMateria[materia] ?? 1) >= 100} className={botao}><Plus size={16} /></button>
                </div>
              </div>
            ))}
          </div>
          {disciplinas.length > 0 && <div className="mt-3 flex justify-between text-sm font-semibold text-brand"><span>Total</span><span>{totalManual}</span></div>}
          {totalManual > 180 && <p role="alert" className="mt-2 text-sm text-red-700">O limite é de 180 questões.</p>}
        </div>
      )}
    </section>
  );
}

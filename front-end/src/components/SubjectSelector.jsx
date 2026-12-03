

const materias = [
  {
    id: 1,
    nome: "Ciências Humanas",
    valor: "ciencias-humanas",
  },
  {
    id: 2,
    nome: "Ciências da Natureza",
    valor: "ciencias-natureza",
  },
  {
    id: 3,
    nome: "Linguagens",
    valor: "linguagens",
  },
  {
    id: 4,
    nome: "Matemática",
    valor: "matematica",
  },
];

export default function SubjectSelector({
  disciplinas,
  setDisciplinas,
}) {
  const alternarMateria = (materia) => {
    setDisciplinas((selecionadas) => {
      if (selecionadas.includes(materia.valor)) {
        return selecionadas.filter(
          (item) => item !== materia.valor
        );
      }

      return [...selecionadas, materia.valor];
    });
  };

  return (
    <section className="border-b border-brand-border pb-7">
      <h2 className="text-base font-semibold text-brand-text mb-4">
        Selecionar Matérias
      </h2>



      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {materias.map((materia) => (
          <label
            key={materia.id}
            className={`flex min-h-14 items-center gap-3 p-3 rounded-lg border transition cursor-pointer ${disciplinas.includes(materia.valor) ? "border-brand bg-brand-soft" : "border-brand-border bg-white hover:border-brand"}`}
          >
            <input
              type="checkbox"
              className="h-4 w-4 shrink-0 accent-brand"
              name="disciplinas"
              value={materia.valor}
              checked={disciplinas.includes(materia.valor)}
              onChange={() => alternarMateria(materia)}
            />

            <span className="text-brand-text">
              {materia.nome}
            </span>
          </label>
        ))}
      </div>
    </section>
  );
}

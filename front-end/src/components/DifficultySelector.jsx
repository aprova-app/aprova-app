

const niveis = ["Fácil", "Médio", "Difícil"];

export default function DifficultySelector({
  dificuldade,
  setDificuldade,
}) {
  return (
    <section className="pb-7">

      <h2 className="text-base font-semibold text-brand-text mb-4">
        Nível de Dificuldade
      </h2>



      <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">

        {niveis.map((nivel) => (

          <label
            key={nivel}
           className={`flex min-h-11 items-center gap-2 sm:justify-center p-3 rounded-lg border cursor-pointer ${dificuldade === nivel ? "border-brand bg-brand-soft" : "border-brand-border bg-white"}`}
          >

           <input
             type="radio"
             name="nivel"
             value={nivel}
             checked={dificuldade === nivel}
             onChange={(e) => setDificuldade(e.target.value)}
             className="accent-brand cursor-pointer"
            />
  


            <span className="text-brand-text font-medium">
              {nivel}
            </span>

          </label>

        ))}

      </div>

    </section>
  );
}

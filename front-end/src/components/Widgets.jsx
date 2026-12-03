export default function Widgets({ challenge = null }) {
  return (
    <div className="rounded-card p-5 text-white bg-gradient-to-br from-violet to-violet-light">
      <span className="text-lg block mb-1">🔥</span>
      <p className="font-bold text-sm m-0">Desafio Diário</p>
      <p className="text-xs text-white/80 mt-1 mb-4">
        {challenge ? challenge.title : "Nenhum desafio carregado ainda"}
      </p>
      <button className="w-full bg-accent text-[#3a2400] font-bold text-[13px] py-2.5 rounded-lg hover:brightness-105">Quiz →</button>
    </div>
  );
}

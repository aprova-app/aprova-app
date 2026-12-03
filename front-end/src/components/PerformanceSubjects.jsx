import { Calculator, Atom, Languages, BookOpen } from "lucide-react";
import SubjectCard from "./SubjectCard";

const materias = [
  { nome: "ciencias-humanas", titulo: "Ciências Humanas", Icone: BookOpen, cor: "#D97706" },
  { nome: "ciencias-natureza", titulo: "Ciências da Natureza", Icone: Atom, cor: "#0891B2" },
  { nome: "linguagens", titulo: "Linguagens", Icone: Languages, cor: "#DC2626" },
  { nome: "matematica", titulo: "Matemática", Icone: Calculator, cor: "#2563EB" },
];
const normalizar = nome => String(nome || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z]/g, "").replace("cienciasdanatureza", "cienciasnatureza");

export default function PerformanceSubjects({ areas = [], carregando = false, erro = false }) {
  return <section aria-label="Acertos por matéria">
    <h2 className="mb-4 text-xl font-bold text-brand">Desempenho por matéria</h2>
    <div className="grid grid-cols-2 gap-4">
      {materias.map(({ nome, titulo, Icone, cor }) => {
        const area = areas.find(item => normalizar(item.name) === normalizar(nome));
        return <SubjectCard key={nome} titulo={titulo} porcentagem={Number(area?.accuracy_percentage || 0)} respondidas={Number(area?.answered_questions || 0)}
          carregando={carregando} erro={erro} corIcone={cor} icone={<Icone size={24} />} />;
      })}
    </div>
    {erro && <p className="mt-3 text-sm text-red-700">Não foi possível carregar os acertos por matéria.</p>}
  </section>;
}

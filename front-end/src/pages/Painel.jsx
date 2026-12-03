import { Link } from "react-router-dom";
import { RefreshCw } from "lucide-react";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";
import RankingCard from "../components/RankingCard";
import ChallengeCard from "../components/ChallengeCard";
import RecentActivity from "../components/RecentActivity";
import PerformanceSubjects from "../components/PerformanceSubjects";
import PageTitle from "../components/PageTitle";
import { useAuth } from "../context/AuthContext";
import { useTotalPoints } from "../hooks/useTotalPoints";
import { useDashboard } from "../hooks/useDashboard";

export default function Painel() {
  const { user } = useAuth();
  const { dados, erro, carregando, recarregar } = useDashboard(user?.id);
  const { pontos, erroPontos } = useTotalPoints(user?.id);

  return <div className="flex min-h-screen flex-col lg:flex-row bg-brand-bg">
    <Sidebar />
    <main className="min-w-0 flex-1 p-4 sm:p-6 lg:p-8">
      <Header />
      <div className="flex flex-wrap items-center justify-between gap-3">
        <PageTitle titulo={`Bem-vindo${user?.nome ? `, ${user.nome}` : ""} ao AprovaApp!`} descricao="Continue seus estudos e acompanhe seu progresso." />
        <div className="mb-6 flex flex-wrap gap-3">
          <Link to="/perfil" className="rounded-xl border border-brand-border bg-white px-4 py-3 font-semibold text-brand hover:bg-brand-soft">Ver meu desempenho</Link>
          <Link to="/provas" className="rounded-xl border border-brand-border bg-white px-4 py-3 font-semibold text-brand hover:bg-brand-soft">Ver minhas provas</Link>
          <Link to="/simulado" className="rounded-xl bg-brand px-4 py-3 font-semibold text-white">Novo simulado</Link>
        </div>
      </div>
      {erro && <div role="alert" className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-red-200 bg-red-50 p-4 text-red-700">
        <p>Não foi possível carregar seu desempenho por matéria e suas atividades recentes. Tente novamente.</p>
        <button type="button" onClick={recarregar} className="inline-flex min-h-10 items-center gap-2 font-semibold hover:underline"><RefreshCw size={16} />Tentar novamente</button>
      </div>}
      <div className="grid items-start gap-6 xl:grid-cols-12">
        <div className="order-2 min-w-0 self-stretch xl:order-1 xl:col-span-8">
          <RankingCard pontos={pontos} erroPontos={erroPontos} className="h-full" />
        </div>
        <div className="order-1 min-w-0 xl:order-2 xl:col-span-4">
          <ChallengeCard key={user?.id || "visitante"} userId={user?.id} />
        </div>
        <div className="order-3 min-w-0 xl:col-span-8">
          <RecentActivity atividades={dados?.recent_exams || []} carregando={carregando} erro={Boolean(erro)} />
        </div>
        <div className="order-4 min-w-0 xl:col-span-4">
          <PerformanceSubjects areas={dados?.subjects || []} carregando={carregando} erro={Boolean(erro)} />
        </div>
      </div>
    </main>
  </div>;
}

import { useState } from "react";
import { ArrowRight, Check, LockKeyhole, User, X } from "lucide-react";
import { Link } from "react-router-dom";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";
import Card from "../components/Card";
import Footer from "../components/Footer";
import Input from "../components/Input";
import PageTitle from "../components/PageTitle";
import { useAuth } from "../context/AuthContext";
import { atualizarUsuario, solicitarRecuperacaoSenha } from "../services/authService";
import { useTotalPoints } from "../hooks/useTotalPoints";
import { useDashboard } from "../hooks/useDashboard";
import PerformanceSummary from "../components/PerformanceSummary";
import PerformanceProgress from "../components/PerformanceProgress";
import DeleteAccount from "../components/DeleteAccount";

function Stat({ label, value }) {
  return (
    <div className="rounded-2xl bg-white/10 p-4">
      <p className="text-xs font-semibold uppercase tracking-wide text-blue-100">{label}</p>
      <p className="mt-1 text-2xl font-bold text-white">{value}</p>
    </div>
  );
}

function ProfileSummary({ user, pontos, erroPontos, dados, carregando, erro }) {
  const points = erroPontos ? "--" : pontos === null ? "..." : pontos.toLocaleString("pt-BR");
  const displayName = user?.nome || user?.email || "Usuário";
  const initials = displayName.slice(0, 2).toUpperCase();

  return (
    <div className="space-y-6">
      <Card className="overflow-hidden border-0 bg-brand text-white shadow-md">
        <div className="flex items-center gap-4">
          <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-full bg-white text-xl font-bold text-brand">
            {initials}
          </div>
          <div className="min-w-0">
            <h2 className="truncate text-xl font-bold">{displayName}</h2>
            <p className="mt-1 text-sm text-blue-100">Seu resumo de estudos</p>
          </div>
        </div>

        <div className="mt-7">
          <Stat label="Pontos" value={points} />
        </div>

        {erroPontos && <p role="alert" className="mt-3 text-sm text-white">Não foi possível carregar seus pontos.</p>}

      </Card>
      <PerformanceSummary dados={dados} carregando={carregando} erro={Boolean(erro)} />
      <div className="flex flex-wrap gap-4 text-sm font-semibold text-brand">
        <Link to="/painel" className="inline-flex min-h-10 items-center hover:underline">Voltar ao início</Link>
        <Link to="/provas" className="inline-flex min-h-10 items-center hover:underline">Ver histórico de provas</Link>
      </div>
    </div>
  );
}

export default function Perfil() {
  const { user, loading, refreshUser } = useAuth();
  const { pontos, erroPontos } = useTotalPoints(user?.id);
  const { dados, carregando, erro, recarregar } = useDashboard(user?.id);
  const [form, setForm] = useState({
    nome: user?.nome || "",
    email: user?.email || "",
  });
  const [status, setStatus] = useState({ type: "", message: "" });
  const [saving, setSaving] = useState(false);
  const [passwordRequestStatus, setPasswordRequestStatus] = useState({ type: "", message: "" });
  const [requestingPassword, setRequestingPassword] = useState(false);

  function handleChange(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
    setStatus({ type: "", message: "" });
  }

  function handleCancel() {
    setForm({ nome: user?.nome || "", email: user?.email || "" });
    setStatus({ type: "", message: "" });
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setSaving(true);
    setStatus({ type: "", message: "" });
    try {
      const response = await atualizarUsuario({ nome: form.nome });
      if (!response.ok) {
        setStatus({ type: "error", message: response.status === 405 ? "A atualização de perfil ainda não está disponível na API." : "Não foi possível salvar suas alterações." });
        return;
      }
      const atualizado = await refreshUser({ silent: true });
      if (!atualizado) return;
      setStatus({ type: "success", message: "Alterações salvas com sucesso." });
    } catch {
      setStatus({ type: "error", message: "Não foi possível conectar ao servidor." });
    } finally {
      setSaving(false);
    }
  }

  async function handlePasswordResetRequest() {
    setRequestingPassword(true);
    setPasswordRequestStatus({ type: "", message: "" });
    try {
      const response = await solicitarRecuperacaoSenha();
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        setPasswordRequestStatus({
          type: "error",
          message: payload?.detail || payload?.email?.[0] || "Não foi possível solicitar a redefinição de senha.",
        });
        return;
      }
      setPasswordRequestStatus({
        type: "success",
        message: "Enviamos um link de redefinição para o e-mail da sua conta.",
      });
    } catch {
      setPasswordRequestStatus({ type: "error", message: "Não foi possível contatar o servidor." });
    } finally {
      setRequestingPassword(false);
    }
  }

  if (loading) {
    return <div className="flex min-h-screen items-center justify-center bg-brand-bg text-brand">Carregando perfil...</div>;
  }

  return (
    <div className="flex min-h-screen flex-col lg:flex-row bg-brand-bg">
      <Sidebar />
      <main className="min-w-0 flex-1 p-4 sm:p-6 lg:p-8">
        <Header />
        <PageTitle titulo="Perfil" descricao="Gerencie suas informações pessoais" />

        <div className="mt-8 grid grid-cols-1 gap-6 xl:grid-cols-[minmax(0,1fr)_360px]">
          <div className="space-y-6">
            <Card className="bg-white">
              <div className="mb-6 flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-soft text-brand"><User size={20} /></div>
                <div><h2 className="text-xl font-bold text-brand-text">Perfil</h2><p className="text-sm text-brand-muted">Atualize suas informações pessoais</p></div>
              </div>
              <form onSubmit={handleSubmit} className="space-y-5">
                <label className="block text-sm font-semibold text-brand-text">Nome completo<Input name="nome" value={form.nome} onChange={handleChange} required placeholder="Seu nome completo" /></label>
                <label className="block text-sm font-semibold text-brand-text">E-mail<Input name="email" type="email" value={form.email} readOnly placeholder="seu@email.com" /><span className="mt-2 block text-xs font-normal text-brand-muted">O e-mail de acesso não pode ser alterado pelo perfil.</span></label>
                {status.message && <p className={`rounded-xl px-4 py-3 text-sm ${status.type === "success" ? "bg-green-50 text-green-700" : "bg-red-50 text-red-700"}`}>{status.message}</p>}
                <div className="flex flex-wrap justify-end gap-3 border-t border-brand-border pt-5">
                  <button type="button" onClick={handleCancel} className="flex items-center gap-2 rounded-2xl border border-brand-border px-5 py-3 font-semibold text-brand-muted transition hover:bg-brand-bg"><X size={17} /> Cancelar</button>
                  <button type="submit" disabled={saving} className="flex items-center gap-2 rounded-2xl bg-brand px-5 py-3 font-semibold text-white transition hover:bg-brand-dark disabled:cursor-not-allowed disabled:opacity-60">{saving ? "Salvando..." : <><Check size={17} /> Salvar alterações</>}</button>
                </div>
              </form>
            </Card>

            <Card className="bg-white">
              <div className="flex items-center gap-4">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-soft text-brand"><LockKeyhole size={21} /></div>
                <div className="min-w-0"><h2 className="text-lg font-bold text-brand-text">Segurança</h2><p className="text-sm text-brand-muted">Mantenha sua conta segura.</p></div>
              </div>
              <button type="button" onClick={handlePasswordResetRequest} disabled={requestingPassword} className="mt-5 inline-flex items-center gap-2 font-semibold text-brand transition hover:text-brand-dark disabled:cursor-not-allowed disabled:opacity-60">
                {requestingPassword ? "Enviando..." : "Mude sua senha"} <ArrowRight size={17} />
              </button>
              {passwordRequestStatus.message && (
                <p role={passwordRequestStatus.type === "error" ? "alert" : "status"} aria-live="polite" className={`mt-3 rounded-xl px-4 py-3 text-sm ${passwordRequestStatus.type === "success" ? "bg-green-50 text-green-700" : "bg-red-50 text-red-700"}`}>
                  {passwordRequestStatus.message}
                </p>
              )}
            </Card>
            <PerformanceProgress atividades={dados?.recent_exams || []} carregando={carregando} erro={Boolean(erro)} />
            <DeleteAccount />
            {erro && <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
              <p>Não foi possível carregar seu desempenho.</p>
              <button type="button" onClick={recarregar} className="mt-2 min-h-10 font-semibold hover:underline">Tentar novamente</button>
            </div>}
          </div>
          <ProfileSummary user={user} pontos={pontos} erroPontos={erroPontos} dados={dados} carregando={carregando} erro={erro} />
        </div>
        <Footer />
      </main>
    </div>
  );
}

import { useState } from "react";
import { Trash2 } from "lucide-react";
import Card from "./Card";
import { excluirConta } from "../services/authService";
import { useAuth } from "../context/AuthContext";

export default function DeleteAccount() {
  const { encerrarSessao } = useAuth();
  const [aberto, setAberto] = useState(false);
  const [senha, setSenha] = useState("");
  const [confirmado, setConfirmado] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState("");

  function cancelar() {
    setAberto(false);
    setSenha("");
    setConfirmado(false);
    setErro("");
  }

  async function enviar(event) {
    event.preventDefault();
    if (enviando || !confirmado || !senha) return;
    setEnviando(true);
    setErro("");
    try {
      const resposta = await excluirConta(senha);
      if (!resposta.ok) {
        const dados = await resposta.json().catch(() => ({}));
        setErro(dados.password?.[0] || (resposta.status === 429
          ? "Muitas tentativas. Aguarde antes de tentar novamente."
          : "Não foi possível excluir sua conta. Tente novamente."));
        return;
      }
      setSenha("");
      encerrarSessao();
    } catch {
      setErro("Não foi possível conectar ao servidor. Sua exclusão não foi confirmada.");
    } finally {
      setEnviando(false);
    }
  }

  return <Card className="bg-white">
    <h2 className="flex items-center gap-3 text-lg font-bold text-brand-text"><Trash2 size={20} aria-hidden="true" />Excluir conta</h2>
    <p className="mt-3 text-sm leading-6 text-brand-muted">A exclusão remove definitivamente sua conta, simulados, respostas, redações e pontuação do aplicativo. Essa ação não pode ser desfeita.</p>
    {!aberto ? <button type="button" onClick={() => setAberto(true)} className="mt-4 min-h-11 font-semibold text-red-700 hover:underline">Excluir minha conta</button>
      : <form onSubmit={enviar} className="mt-5 space-y-4">
        <label className="block text-sm font-semibold text-brand-text">Senha atual
          <input autoComplete="current-password" type="password" required maxLength={128} value={senha} disabled={enviando} onChange={e => setSenha(e.target.value)} className="mt-2 block min-h-11 w-full rounded-xl border border-brand-border bg-brand-bg px-4 py-3" />
        </label>
        <label className="flex items-start gap-3 text-sm leading-6 text-brand-text"><input type="checkbox" checked={confirmado} disabled={enviando} onChange={e => setConfirmado(e.target.checked)} className="mt-1 h-4 w-4 shrink-0" />Entendo que minha conta e meus dados serão excluídos definitivamente.</label>
        {erro && <p role="alert" className="text-sm text-red-700">{erro}</p>}
        <div className="flex flex-wrap gap-3">
          <button type="button" disabled={enviando} onClick={cancelar} className="min-h-11 rounded-xl border border-brand-border px-4 py-3 font-semibold text-brand">Cancelar exclusão</button>
          <button type="submit" disabled={enviando || !confirmado || !senha} className="min-h-11 rounded-xl bg-red-700 px-4 py-3 font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50">{enviando ? "Excluindo..." : "Confirmar exclusão definitiva"}</button>
        </div>
      </form>}
  </Card>;
}

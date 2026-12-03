import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import Card from "../components/Card";
import Button from "../components/Button";
import Input from "../components/Input";
import { confirmarRecuperacaoSenha, solicitarRecuperacaoSenha } from "../services/authService";

export default function RedefinirSenha() {
  const { uid, token } = useParams();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [form, setForm] = useState({ password: "", password2: "" });
  const [status, setStatus] = useState({ type: "", message: "" });
  const [loading, setLoading] = useState(false);
  const isTokenFlow = Boolean(uid && token);

  function handleChange(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
    setStatus({ type: "", message: "" });
  }

  async function handleRequestRecovery(event) {
    event.preventDefault();
    if (!email.trim()) {
      setStatus({ type: "error", message: "Informe o e-mail da sua conta." });
      return;
    }

    setLoading(true);
    setStatus({ type: "", message: "" });
    try {
      const response = await solicitarRecuperacaoSenha(email);
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        const message = payload?.detail || payload?.email?.[0] || "Não foi possível solicitar a redefinição de senha.";
        setStatus({ type: "error", message: message });
        return;
      }
      setStatus({ type: "success", message: payload.detail || "Se a conta existir, um e-mail de recuperação foi enviado." });
      setEmail("");
    } catch {
      setStatus({ type: "error", message: "Não foi possível contatar o servidor." });
    } finally {
      setLoading(false);
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!uid || !token) {
      setStatus({ type: "error", message: "Link de redefinição inválido." });
      return;
    }

    if (!form.password || !form.password2) {
      setStatus({ type: "error", message: "Preencha a nova senha e a confirmação." });
      return;
    }

    if (form.password !== form.password2) {
      setStatus({ type: "error", message: "As senhas não coincidem." });
      return;
    }

    setLoading(true);
    setStatus({ type: "", message: "" });

    try {
      const response = await confirmarRecuperacaoSenha(uid, token, form.password, form.password2);
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        const detail = payload?.non_field_errors?.[0] || payload?.detail || payload?.token?.[0] || payload?.uid?.[0] || "Não foi possível redefinir sua senha.";
        setStatus({ type: "error", message: detail });
        return;
      }

      setStatus({ type: "success", message: payload.detail || "Senha redefinida com sucesso." });
      setForm({ password: "", password2: "" });
      setTimeout(() => navigate("/login", { replace: true }), 1500);
    } catch {
      setStatus({ type: "error", message: "Ocorreu um erro inesperado ao redefinir a senha." });
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-brand-bg p-4">
      <Card className="w-full max-w-lg bg-white">
        <div className="mb-6 text-center">
          <h1 className="text-3xl font-bold text-brand">{isTokenFlow ? "Redefinir senha" : "Recuperar senha"}</h1>
          <p className="mt-2 text-sm text-brand-muted">
            {isTokenFlow ? "Escolha uma nova senha para sua conta." : "Informe seu e-mail para receber um link de redefinição."}
          </p>
        </div>

        {isTokenFlow ? (
          <form onSubmit={handleSubmit} className="space-y-5">
            <label className="block text-sm font-semibold text-brand-text">
              Nova senha
              <Input name="password" type="password" value={form.password} onChange={handleChange} placeholder="Digite sua nova senha" autoComplete="new-password" />
            </label>

            <label className="block text-sm font-semibold text-brand-text">
              Confirmar nova senha
              <Input name="password2" type="password" value={form.password2} onChange={handleChange} placeholder="Confirme sua nova senha" autoComplete="new-password" />
            </label>

            {status.message && (
              <p className={`rounded-xl px-4 py-3 text-sm ${status.type === "success" ? "bg-green-50 text-green-700" : "bg-red-50 text-red-700"}`}>
                {status.message}
              </p>
            )}

            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? "Redefinindo..." : "Redefinir senha"}
            </Button>
          </form>
        ) : (
          <form onSubmit={handleRequestRecovery} className="space-y-5">
            <label className="block text-sm font-semibold text-brand-text">
              E-mail cadastrado
              <Input name="email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="Digite seu e-mail" autoComplete="email" />
            </label>

            {status.message && (
              <p className={`rounded-xl px-4 py-3 text-sm ${status.type === "success" ? "bg-green-50 text-green-700" : "bg-red-50 text-red-700"}`}>
                {status.message}
              </p>
            )}

            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? "Enviando..." : "Solicitar redefinição"}
            </Button>
          </form>
        )}
      </Card>
    </div>
  );
}

import { useEffect, useState, useCallback, useRef } from "react";
import AuthContext from "./AuthContext";
import { usuarioAtual, login as apiLogin, logout as apiLogout, ensureCsrfCookie } from "../services/authService";
import { SESSAO_EXPIRADA } from "../services/session";
import { useNavigate } from "react-router-dom";
import { useSimulado } from "./SimuladoContext";

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();
  const { setSimulado } = useSimulado();
  const versaoSessao = useRef(0);

  const refreshUser = useCallback(async ({ silent = false } = {}) => {
    const versao = ++versaoSessao.current;
    if (!silent) setLoading(true);
    try {
      const res = await usuarioAtual();
      if (versao !== versaoSessao.current) return false;
      if (!res.ok) {
        setUser(null);
        return false;
      }
      const data = await res.json();
      if (versao !== versaoSessao.current) return false;
      setUser(data);
      return true;
    } catch {
      if (versao === versaoSessao.current) setUser(null);
      return false;
    } finally {
      if (!silent && versao === versaoSessao.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    let ativo = true;
    (async () => {
      try {
        await ensureCsrfCookie();
      } catch {
        // A consulta da sessao ainda pode recuperar o usuario autenticado.
      }
      if (ativo) await refreshUser();
    })();
    return () => { ativo = false; };
  }, [refreshUser]);

  async function login(email, password) {
    const res = await apiLogin(email, password);
    if (!res.ok) return res;
    await refreshUser();
    return res;
  }

  const encerrarSessao = useCallback(() => {
    versaoSessao.current++;
    setLoading(false);
    setSimulado(null);
    setUser(null);
    navigate("/login", { replace: true });
  }, [navigate, setSimulado]);

  // Refresh token expirado ou revogado durante o uso: sai da conta em vez de ficar
  // com a tela "logada" e todas as chamadas falhando.
  useEffect(() => {
    if (!user) return undefined;
    window.addEventListener(SESSAO_EXPIRADA, encerrarSessao);
    return () => window.removeEventListener(SESSAO_EXPIRADA, encerrarSessao);
  }, [user, encerrarSessao]);

  async function logout() {
    try {
      await apiLogout();
    } catch {
      return false;
    } finally {
      encerrarSessao();
    }
    return true;
  }

  const value = {
    user,
    loading,
    isAuthenticated: Boolean(user),
    login,
    logout,
    encerrarSessao,
    refreshUser,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}


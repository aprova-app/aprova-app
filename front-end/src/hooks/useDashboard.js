import { useEffect, useState } from "react";
import { buscarDashboard } from "../services/mockExamService";

export function useDashboard(userId) {
  const [estado, setEstado] = useState(null);
  const [tentativa, setTentativa] = useState(0);

  useEffect(() => {
    if (!userId) return;
    const controller = new AbortController();
    let sequencia = 0;
    async function carregar() {
      const requisicao = ++sequencia;
      try {
        const dados = await buscarDashboard({ signal: controller.signal });
        if (!controller.signal.aborted && requisicao === sequencia) {
          setEstado({ userId, dados, erro: "" });
        }
      } catch (error) {
        if (!controller.signal.aborted && requisicao === sequencia) {
          setEstado({ userId, dados: null, erro: error.message });
        }
      }
    }
    carregar();
    const aoFocar = () => { if (document.visibilityState === "visible") carregar(); };
    window.addEventListener("focus", aoFocar);
    return () => {
      controller.abort();
      window.removeEventListener("focus", aoFocar);
    };
  }, [userId, tentativa]);

  const atual = estado?.userId === userId ? estado : null;
  return {
    dados: atual?.dados ?? null,
    erro: atual?.erro ?? "",
    carregando: Boolean(userId) && !atual,
    recarregar: () => setTentativa(valor => valor + 1),
  };
}

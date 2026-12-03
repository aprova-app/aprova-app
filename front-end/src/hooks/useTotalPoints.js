import { useEffect, useState } from "react";
import { buscarRecomendacao } from "../services/mockExamService";

export function useTotalPoints(userId) {
  const [estado, setEstado] = useState(null);
  useEffect(() => {
    if (!userId) return;
    const controller = new AbortController();
    let sequencia = 0;
    async function carregar() {
      const requisicao = ++sequencia;
      try {
        const dados = await buscarRecomendacao({ signal: controller.signal });
        if (!controller.signal.aborted && requisicao === sequencia) {
          setEstado({ userId, pontos: Number(dados.total_points), desempenho: dados.subjects || [], erroPontos: false });
        }
      } catch {
        if (!controller.signal.aborted && requisicao === sequencia) {
          setEstado({ userId, pontos: null, desempenho: null, erroPontos: true });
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
  }, [userId]);
  return estado?.userId === userId
    ? { pontos: estado.pontos, desempenho: estado.desempenho, erroPontos: estado.erroPontos }
    : { pontos: null, desempenho: null, erroPontos: false };
}

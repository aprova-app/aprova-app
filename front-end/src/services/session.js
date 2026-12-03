const AUTH_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api/usuarios";

export const SESSAO_EXPIRADA = "aprova:sessao-expirada";

export function getCookie(name) {
  const cookie = document.cookie.split("; ").find((item) => item.startsWith(`${name}=`));
  return cookie ? decodeURIComponent(cookie.split("=").slice(1).join("=")) : null;
}

let renovacaoEmAndamento = null;

// Renova o access token pelo cookie de refresh. Chamadas simultaneas compartilham a mesma
// requisicao: com rotacao + blacklist, dois refreshes paralelos derrubariam a sessao.
export function renovarSessao() {
  if (!renovacaoEmAndamento) {
    renovacaoEmAndamento = fetch(`${AUTH_URL}/token/refresh/`, {
      method: "POST",
      credentials: "include",
      headers: { "X-CSRFToken": getCookie("csrftoken") || "" },
    })
      .then((response) => response.ok)
      .catch(() => false)
      .finally(() => {
        renovacaoEmAndamento = null;
      });
  }
  return renovacaoEmAndamento;
}

export function avisarSessaoExpirada() {
  window.dispatchEvent(new Event(SESSAO_EXPIRADA));
}

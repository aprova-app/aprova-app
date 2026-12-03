import { getCookie, renovarSessao } from "./session";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api/usuarios";

// Rotas publicas: um 401 nelas e resposta do proprio endpoint, nao token expirado.
const SEM_RENOVACAO = new Set([
  "/csrf/", "/login/", "/registro/", "/token/refresh/",
  "/password-reset/request/", "/password-reset/confirm/",
]);

async function request(path, options = {}, retry = true) {
  const method = options.method || "GET";
  const headers = new Headers(options.headers);
  if (method !== "GET" && method !== "HEAD") {
    headers.set("X-CSRFToken", getCookie("csrftoken") || "");
  }

  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    method,
    headers,
    credentials: "include",
  });

  if (response.status === 401 && retry && !SEM_RENOVACAO.has(path)) {
    if (await renovarSessao()) return request(path, options, false);
  }
  return response;
}

export async function ensureCsrfCookie() {
  return request("/csrf/", {}, false);
}

export async function login(email, password) {
  return request("/login/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
}

export async function registrar(nome, email, password, password2) {
  return request("/registro/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ nome, email, password, password2 }),
  });
}

export async function usuarioAtual() {
  return request("/me/");
}

export async function atualizarUsuario(dados) {
  return request("/me/", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(dados),
  });
}

export async function solicitarRecuperacaoSenha(email = "") {
  return request("/password-reset/request/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email }),
  });
}

export async function confirmarRecuperacaoSenha(uid, token, password, password2) {
  return request("/password-reset/confirm/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ uid, token, password, password2 }),
  });
}

export async function logout() {
  return request("/logout/", { method: "POST" });
}

export async function excluirConta(password) {
  return request("/me/", {
    method: "DELETE",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ password, confirm: true }),
  });
}

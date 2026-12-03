import { avisarSessaoExpirada, getCookie, renovarSessao } from "./session";

export { getCookie };

const API_URL = (import.meta.env.VITE_MOCK_EXAM_API_URL || "http://localhost:8000/api/v1").replace(/\/$/, "");

export async function request(path, options = {}, retry = true) {
  const response = await fetch(`${API_URL}${path}`, {
    credentials: "include",
    ...options,
  });

  // O access token dura 15 min: renova pelo refresh e repete a chamada uma vez.
  if (response.status === 401 && retry) {
    if (await renovarSessao()) return request(path, options, false);
    avisarSessaoExpirada();
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const detalhes = data?.detail || (data && Object.values(data).flat().filter(item => typeof item === "string").join(" "));
    const message = typeof detalhes === "string" && detalhes ? detalhes : `Erro na API (HTTP ${response.status}).`;
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }

  return data;
}

export function listarExames() {
  return request("/exams/");
}

export function listarEdicoes(examId) {
  return request(`/exams/${encodeURIComponent(examId)}/editions/`);
}

export function listarDisciplinas() {
  return request("/subjects/");
}

export function listarIdiomas() {
  return request("/languages/");
}

export function listarNiveisDificuldade() {
  return request("/difficulty-levels/");
}

export function criarSimulado(dados) {
  return request("/mock-exams/", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": getCookie("csrftoken") || "",
    },
    body: JSON.stringify(dados),
  });
}

export function buscarSimulado(simuladoId) {
  return request(`/mock-exams/${encodeURIComponent(simuladoId)}/`);
}

export function salvarResposta(simuladoId, questaoId, alternativaId) {
  return request(`/mock-exams/${encodeURIComponent(simuladoId)}/answers/${encodeURIComponent(questaoId)}/`, {
    method: "PUT",
    keepalive: true,
    headers: { "Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken") || "" },
    body: JSON.stringify({ alternative_id: alternativaId }),
  });
}

export function refazerSimulado(id) {
  return request(`/mock-exams/${encodeURIComponent(id)}/retake/`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken") || "" },
    body: JSON.stringify({}),
  });
}

export function buscarResultado(id) {
  return request(`/mock-exams/${encodeURIComponent(id)}/result/`);
}

export function listarHistorico(page = 1) {
  return request(`/mock-exams/history/?page=${page}`);
}

export function buscarRecomendacao(options = {}) {
  return request("/practice/recommendation/", { cache: "no-store", ...options });
}

export function buscarDashboard(options = {}) {
  return request("/dashboard/", { cache: "no-store", ...options });
}

export function buscarDesafioDiario() {
  return request("/daily-challenge/");
}

export function iniciarDesafioDiario() {
  return request("/daily-challenge/", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken") || "" },
    body: JSON.stringify({}),
  });
}

export function criarPratica(mode, question_count) {
  return request("/practice/", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken") || "" },
    body: JSON.stringify({ mode, question_count }),
  });
}

export function finalizarSimulado(id, answers, essay) {
  return request(`/mock-exams/${encodeURIComponent(id)}/submit/`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken") || "" },
    body: JSON.stringify({ answers, ...(essay ? { essay } : {}) }),
  });
}

import { request, getCookie } from "./mockExamService";

function escrever(path, data = {}, method = "POST") {
  return request(path, { method,
    headers: { "Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken") || "" },
    body: JSON.stringify(data) });
}
const caminho = id => `/essays/${encodeURIComponent(id)}/`;
export const opcoesRedacao = () => request("/essay-options/");
export const criarRedacao = () => escrever("/essays/");
export const buscarRedacao = id => request(caminho(id));
export const salvarRedacao = (id, data) => escrever(caminho(id), data, "PATCH");
export const enviarRedacao = (id, data) => escrever(`${caminho(id)}submit/`, data);
export const analisarRedacao = (id, repetir = false) => escrever(`${caminho(id)}${repetir ? "retry-analysis" : "analyze"}/`);
export const refazerRedacao = id => escrever(`${caminho(id)}retake/`);
export const listarRedacoes = (offset = 0) => request(`/essays/?limit=20&offset=${offset}`);

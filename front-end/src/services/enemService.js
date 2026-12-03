const API_URL = "http://127.0.0.1:8000/api/enem";

export async function gerarSimulado(dados) {
  console.log("Enviando:", dados);

  const response = await fetch(`${API_URL}/simulados`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(dados),
  });

  console.log("Status:", response.status);

  const json = await response.json();

  console.log("Resposta:", json);

  return json;
}
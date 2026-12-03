import { useEffect, useRef, useState } from "react";
import { enviarRedacao, salvarRedacao } from "../services/essayService";

export default function EssayEditor({ redacao, onEnviado, onEnviar, onVoltar }) {
  const [atual, setAtual] = useState(redacao);
  const [texto, setTexto] = useState(redacao.text || "");
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState("");
  const [mensagem, setMensagem] = useState("");
  const bloqueio = useRef(false);
  const textoNormalizado = texto.replace(/\r\n?/g, "\n").trim();
  const tamanho = [...textoNormalizado].length;
  const excedeLimite = tamanho > 12000;
  const alterado = texto !== atual.text;
  useEffect(() => {
    if (!alterado) return;
    const avisar = event => { event.preventDefault(); event.returnValue = ""; };
    window.addEventListener("beforeunload", avisar);
    return () => window.removeEventListener("beforeunload", avisar);
  }, [alterado]);

  async function executar(enviar) {
    if (bloqueio.current || excedeLimite || (enviar && tamanho < 300)) return;
    bloqueio.current = true; setOcupado(true); setErro(""); setMensagem("");
    try {
      if (enviar) {
        const dados = { text: textoNormalizado, version: atual.version, ai_processing_consent: true };
        if (onEnviar) await onEnviar(dados);
        else { const enviada = await enviarRedacao(atual.id, dados); onEnviado(enviada); }
      } else {
        const salva = await salvarRedacao(atual.id, { text: textoNormalizado, version: atual.version });
        setAtual(salva); setTexto(salva.text); setMensagem("Rascunho salvo.");
      }
    } catch (error) { setErro(error.status === 409 ? "A redação foi atualizada. Salve uma cópia do seu texto e recarregue a página." : error.message); }
    finally { bloqueio.current = false; setOcupado(false); }
  }

  return <section className="rounded-2xl border border-brand-border bg-white p-5 md:p-8">
    <p className="text-sm font-semibold text-brand">Redação</p>
    <h2 className="mt-2 text-xl font-bold text-brand-text">{atual.topic?.theme}</h2>
    <p className="mt-3 text-sm text-brand-muted">Escreva um texto dissertativo-argumentativo sobre o tema. A verificação por IA é simples, pode conter erros e não substitui um professor ou a correção oficial do ENEM. Fuga total ao tema recebe nota zero.</p>
    {atual.topic?.is_mock && <p className="mt-2 text-xs text-brand-muted">Tema fictício para demonstração acadêmica.</p>}
    <label htmlFor={`texto-redacao-${atual.id}`} className="mt-6 block font-semibold">Seu texto</label>
    <textarea id={`texto-redacao-${atual.id}`} value={texto} maxLength={24000} disabled={ocupado}
      onChange={event => { setTexto(event.target.value); setMensagem(""); }} rows={16}
      className="mt-2 w-full resize-y rounded-xl border border-brand-border p-4 leading-7 text-brand-text focus:outline-none focus:ring-2 focus:ring-brand" />
    <p className="mt-2 text-sm text-brand-muted">{tamanho} / 12.000 caracteres. Mínimo de 300 para enviar. {alterado ? "Há alterações não salvas." : "Rascunho salvo."}</p>
    {excedeLimite && <p role="alert" className="mt-2 text-sm text-red-700">O texto ultrapassa o limite de 12.000 caracteres.</p>}
    {erro && <p role="alert" className="mt-4 text-sm text-red-700">{erro}</p>}
    {mensagem && <p role="status" className="mt-4 text-sm text-green-700">{mensagem}</p>}
    <div className="mt-6 flex flex-wrap gap-3">
      {onVoltar && <button type="button" disabled={ocupado} onClick={onVoltar} className="rounded-lg border border-brand-border px-4 py-3 text-brand">Voltar às questões</button>}
      <button type="button" disabled={ocupado || !alterado || excedeLimite} onClick={() => executar(false)} className="rounded-lg border border-brand-border px-4 py-3 font-semibold text-brand disabled:opacity-50">Salvar rascunho</button>
      <button type="button" disabled={ocupado || tamanho < 300 || excedeLimite} onClick={() => executar(true)} className="rounded-lg bg-brand px-5 py-3 font-semibold text-white disabled:opacity-50">{ocupado ? "Salvando..." : onEnviar ? "Finalizar simulado e enviar para análise por IA" : "Enviar para análise por IA"}</button>
    </div>
  </section>;
}

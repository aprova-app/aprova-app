import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkBreaks from "remark-breaks";
import { alternativeMarkdown } from "../utils/alternativeMarkdown";

function AlternativeImage({ src, alt }) {
  const [falhou, setFalhou] = useState(false);
  return falhou
    ? <p role="status" className="text-sm text-red-700">Imagem da alternativa indisponível.</p>
    : <img src={src} alt={alt || "Imagem da alternativa"} onError={() => setFalhou(true)} className="my-3 max-h-96 max-w-full object-contain" loading="lazy" />;
}

export default function AlternativeContent({ alternativa }) {
  const texto = alternativa?.text?.trim();
  const temTexto = Boolean(texto && texto !== "-");
  const imagem = alternativa?.image_url?.trim();
  return (
    <div className="min-w-0 flex-1 break-words leading-6 [&_p]:mb-2 [&_p:last-child]:mb-0">
      {temTexto && <ReactMarkdown remarkPlugins={[remarkBreaks]} components={{ img: ({ src, alt }) => <AlternativeImage key={src} src={src} alt={alt} /> }}>{alternativeMarkdown(texto)}</ReactMarkdown>}
      {imagem && !texto?.includes(imagem) && <AlternativeImage key={imagem} src={imagem} alt={`Imagem da alternativa ${alternativa.letter}`} />}
      {!temTexto && !imagem && <p className="text-sm text-red-700">Conteúdo da alternativa indisponível.</p>}
    </div>
  );
}

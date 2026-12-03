import Card from "./Card";
import ReactMarkdown from "react-markdown";
import remarkBreaks from "remark-breaks";
import AlternativeContent from "./AlternativeContent";

const markdownComponents = {
  p: ({ children }) => (
    <p className="mb-4 last:mb-0">{children}</p>
  ),

  strong: ({ children }) => (
    <strong className="font-semibold text-brand-text">
      {children}
    </strong>
  ),

  img: ({ src, alt }) => (
    <img
      src={src}
      alt={alt || "Imagem da questão"}
      className="mx-auto my-5 max-h-[32rem] max-w-full object-contain"
      loading="lazy"
    />
  ),
};

export default function QuestionCard({
  questao,
  respostaSelecionada,
  onSelecionarResposta,
  bloqueado = false,
}) {
  if (!questao) {
    return (
      <Card>
        <p className="text-brand-muted">
          Nenhuma questão disponível.
        </p>
      </Card>
    );
  }

  return (
    <Card>
      <span className="inline-block bg-brand-soft text-brand px-4 py-2 rounded-full text-sm font-medium mb-6">
        Questão {questao.nr_ordem}
      </span>

      <div className="text-2xl font-bold text-brand-text">
        <ReactMarkdown
          remarkPlugins={[remarkBreaks]}
          components={markdownComponents}
        >
          {questao.statement || ""}
        </ReactMarkdown>
      </div>

      {questao.introduction &&
        questao.introduction !== "-" && (
          <div className="mt-4 text-brand-muted leading-7">
            <ReactMarkdown
              remarkPlugins={[remarkBreaks]}
              components={markdownComponents}
            >
              {questao.introduction}
            </ReactMarkdown>
          </div>
        )}

      <div className="mt-8 space-y-3">
        {questao.alternatives?.map((alternativa) => (
          <label
            key={alternativa.id}
            className={`flex items-start gap-4 border rounded-xl p-4 transition cursor-pointer ${
              respostaSelecionada === alternativa.id
                ? "border-brand bg-brand-soft"
                : "border-brand-border hover:border-brand hover:bg-brand-soft"
            }`}
          >
            <input
              type="radio"
              disabled={bloqueado}
              name={`alternativa-${questao.id}`}
              value={alternativa.id}
              checked={
                respostaSelecionada === alternativa.id
              }
              onChange={() =>
                onSelecionarResposta(alternativa.id)
              }
              className="w-5 h-5 mt-1 accent-brand"
            />

            <div className="flex min-w-0 flex-1 gap-2 text-brand-text">
              <strong>{alternativa.letter}</strong>

              <AlternativeContent alternativa={alternativa} />
            </div>
          </label>
        ))}
      </div>
    </Card>
  );
}

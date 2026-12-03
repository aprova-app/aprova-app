import ReactMarkdown from "react-markdown";
import remarkBreaks from "remark-breaks";
import AlternativeContent from "./AlternativeContent";

const markdownComponents = {
  p: ({ children }) => <p className="mb-4 last:mb-0">{children}</p>,
  strong: ({ children }) => <strong className="font-semibold text-brand-text">{children}</strong>,
  img: ({ src, alt }) => (
    <img
      src={src}
      alt={alt || "Imagem da questão"}
      className="mx-auto my-5 max-h-[32rem] max-w-full object-contain"
      loading="lazy"
    />
  ),
};

function MarkdownText({ children, className = "" }) {
  if (!children || children === "-") return null;
  return (
    <div className={className}>
      <ReactMarkdown remarkPlugins={[remarkBreaks]} components={markdownComponents}>
        {children}
      </ReactMarkdown>
    </div>
  );
}

export default function TemporaryMockExamForm({ simulado }) {
  if (!simulado?.questions?.length) return null;

  return (
    <form id="simulado-gerado" className="mx-auto mt-10 max-w-4xl space-y-6 pb-10" onSubmit={(event) => event.preventDefault()}>
      <div className="flex items-end justify-between border-b border-brand-border pb-4">
        <h2 className="text-2xl font-bold text-brand">Simulado #{simulado.number ?? simulado.id}</h2>
        <span className="text-sm text-brand-muted">{simulado.question_count} questões</span>
      </div>

      {simulado.questions.map((questao) => (
        <section key={questao.id} className="overflow-hidden rounded-lg border border-brand-border bg-white">
          <header className="flex items-center justify-between border-b border-brand-border bg-brand-soft px-5 py-3">
            <h3 className="font-semibold text-brand">Questão {questao.nr_ordem}</h3>
            <span className="text-xs text-brand-muted">{questao.nr_ordem} de {simulado.question_count}</span>
          </header>

          <div className="p-5 md:p-7">

            <MarkdownText className="text-[15px] leading-7 text-brand-text">
              {questao.statement}
            </MarkdownText>

            <MarkdownText className="mt-5 text-[15px] font-semibold leading-7 text-brand-text">
              {questao.introduction}
            </MarkdownText>

            <div className="mt-6 space-y-2">
              {questao.alternatives.map((alternativa) => (
                <label
                  key={alternativa.id}
                  className="flex cursor-pointer items-start gap-3 rounded-lg border border-brand-border px-4 py-3 hover:border-brand hover:bg-brand-soft"
                >
                  <input
                    type="radio"
                    name={`questao-${questao.id}`}
                    value={alternativa.id}
                    className="mt-1 h-4 w-4 shrink-0 accent-brand"
                  />
                  <strong className="shrink-0 text-brand">{alternativa.letter}</strong>
                  <AlternativeContent alternativa={alternativa} />
                </label>
              ))}
            </div>
          </div>
        </section>
      ))}
    </form>
  );
}

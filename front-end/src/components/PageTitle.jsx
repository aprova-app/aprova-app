export default function PageTitle({
  titulo,
  descricao,
}) {
  return (
    <section className="mb-8 mt-6">
      <h1 className="break-words text-2xl font-bold text-brand sm:text-3xl">
        {titulo}
      </h1>

      {descricao && (
        <p className="mt-2 max-w-3xl text-base leading-6 text-brand-muted">
          {descricao}
        </p>
      )}
    </section>
  );
}

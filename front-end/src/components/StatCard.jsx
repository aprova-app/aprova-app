import Card from "./Card";

export default function StatCard({
  titulo,
  valor,
  descricao,
  icon,
  className = "",
}) {
  return (
    <Card className={className}>

      <div className="flex items-center justify-between">

        <h3 className="text-lg font-semibold text-brand-text">
          {titulo}
        </h3>

        {icon}

      </div>

      <div className="mt-6">

        <h2 className="text-5xl font-bold text-brand">
          {valor}
        </h2>

        {descricao && (
          <p className="text-brand-muted mt-2">
            {descricao}
          </p>
        )}

      </div>

    </Card>
  );
}

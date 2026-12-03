import Button from "./Button";

export default function WelcomeCard() {
  return (
    <div className="bg-gradient-to-br from-brand to-brand-light rounded-3xl p-8 shadow-sm text-white h-full flex flex-col justify-between">

      <div>

        <span className="inline-flex items-center bg-white/15 px-4 py-2 rounded-full text-sm font-medium">
          👋 Bem-vindo!
        </span>

        <h2 className="text-4xl font-bold mt-6 leading-tight">
          Continue seus estudos.
        </h2>

        <p className="mt-4 text-white/90 leading-7 max-w-xl">
          Organize suas atividades, acompanhe seu progresso
          e prepare-se para conquistar seus objetivos.
        </p>

      </div>

      <div className="mt-10">

        <Button
          variant="secondary"
          className="bg-white text-brand hover:bg-gray-100"
        >
          Começar agora
        </Button>

      </div>

    </div>
  );
}

import { Trophy } from "lucide-react";

export default function ProgressCard() {
  return (
    <div className="bg-blue-600 text-white rounded-2xl p-6 shadow-sm">

      <div className="flex items-center justify-between">

        <div>
          <p className="text-blue-100">
            Pontuação
          </p>

          <h2 className="text-4xl font-bold mt-2">
            0
          </h2>

          <p className="text-blue-100 mt-2">
            pontos
          </p>
        </div>

        <Trophy size={48} />

      </div>

    </div>
  );
}

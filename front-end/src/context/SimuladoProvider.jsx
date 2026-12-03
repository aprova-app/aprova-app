import { useState } from "react";
import SimuladoContext from "./SimuladoContext";

export function SimuladoProvider({ children }) {
  const [simulado, setSimulado] = useState(null);

  return (
    <SimuladoContext.Provider
      value={{
        simulado,
        setSimulado,
      }}
    >
      {children}
    </SimuladoContext.Provider>
  );
}


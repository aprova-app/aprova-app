import { createContext, useContext } from "react";

const SimuladoContext = createContext();

export function useSimulado() {
  return useContext(SimuladoContext);
}

export default SimuladoContext;

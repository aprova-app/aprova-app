import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";

import Login from "./pages/Login";
import Cadastro from "./pages/Cadastro";
import Painel from "./pages/Painel";
import Exercicios from "./pages/Exercicios";
import Resultado from "./pages/Resultado";
import Redacao from "./pages/Redacao";
import GerarSimulado from "./pages/GerarSimulado";
import Provas from "./pages/Provas";
import Perfil from "./pages/Perfil";
import RedefinirSenha from "./pages/RedefinirSenha";
import { SimuladoProvider } from "./context/SimuladoProvider";
import { AuthProvider } from "./context/AuthProvider";
import ProtectedRoute from "./components/ProtectedRoute";

function App() {
  return (
    <SimuladoProvider>
      <BrowserRouter>
        <AuthProvider>
          <Routes>
            <Route path="/redacao" element={<ProtectedRoute><Redacao /></ProtectedRoute>} />
            <Route path="/" element={<Navigate to="/login" replace />} />
            <Route path="/login" element={<Login />} />

            <Route path="/cadastro" element={<Cadastro />} />

            <Route
              path="/painel"
              element={
                <ProtectedRoute>
                  <Painel />
                </ProtectedRoute>
              }
            />

            <Route
              path="/exercicios"
              element={
                <ProtectedRoute>
                  <Exercicios />
                </ProtectedRoute>
              }
            />

            <Route
              path="/resultado"
              element={
                <ProtectedRoute>
                  <Resultado />
                </ProtectedRoute>
              }
            />

            <Route
              path="/simulado"
              element={
                <ProtectedRoute>
                  <GerarSimulado />
                </ProtectedRoute>
              }
            />

            <Route
              path="/provas"
              element={
                <ProtectedRoute>
                  <Provas />
                </ProtectedRoute>
              }
            />

            <Route
              path="/perfil"
              element={
                <ProtectedRoute>
                  <Perfil />
                </ProtectedRoute>
              }
            />

            <Route path="/redefinir-senha" element={<RedefinirSenha />} />
            <Route path="/redefinir-senha/:uid/:token" element={<RedefinirSenha />} />
          </Routes>
        </AuthProvider>
      </BrowserRouter>
    </SimuladoProvider>
  );
}

export default App;

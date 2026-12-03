import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  FaUserCircle,
  FaEnvelope,
  FaLock,
  FaEye,
  FaEyeSlash,
} from "react-icons/fa";
import { useAuth } from "../context/AuthContext";
import { useLocation } from "react-router-dom";

export default function Login() {

  const [showPassword, setShowPassword] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);

  const navigate = useNavigate();
  const location = useLocation();
  const { login: authLogin } = useAuth();

  async function entrar() {
    setErro("");
    setEnviando(true);
    try {
      const response = await authLogin(email, password);
      if (!response.ok) {
        const data = await response.json();
        setErro(data.detail || "Não foi possível entrar. Verifique seus dados.");
        return;
      }
      const from = location.state?.from?.pathname || "/painel";
      navigate(from, { replace: true });
    } catch {
      setErro("Não foi possível conectar ao servidor.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="min-h-screen bg-brand-bg flex flex-col justify-center items-center p-5 [@media(max-width:480px)]:p-[15px]">

      <h1 className="text-brand-dark mb-[30px] text-3xl font-bold [@media(max-width:480px)]:text-[28px]">
        AprovaApp
      </h1>

      <div className="w-full max-w-[360px] bg-brand p-[35px] rounded-[15px] shadow-[0_5px_15px_rgba(0,0,0,0.2)] text-white box-border [@media(max-width:768px)]:max-w-[400px] [@media(max-width:768px)]:p-[30px] [@media(max-width:480px)]:p-5">

        <FaUserCircle className="text-[70px] block mx-auto mb-[15px] [@media(max-width:480px)]:text-[55px]" />

        <h2 className="text-center mb-[5px]">Bem-vindo!</h2>

        <p className="text-center text-sm">Sua jornada de sucesso acadêmico começa agora.</p>

        <label className="block mt-5 mb-1.5 text-sm">E-mail</label>

        <div className="flex items-center bg-brand-light p-3 rounded-lg w-full box-border border-2 border-transparent focus-within:border-white">
          <FaEnvelope />
          <input
            type="email"
            placeholder="Digite seu e-mail"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            className="border-none bg-transparent text-white w-full ml-2.5 outline-none min-w-0 text-base placeholder:text-brand-placeholder"
          />
        </div>

        <label className="block mt-5 mb-1.5 text-sm">Senha</label>

        <div className="flex items-center bg-brand-light p-3 rounded-lg w-full box-border border-2 border-transparent focus-within:border-white">

          <FaLock />

          <input
            type={showPassword ? "text" : "password"}
            placeholder="Digite sua senha"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            className="border-none bg-transparent text-white w-full ml-2.5 outline-none min-w-0 text-base placeholder:text-brand-placeholder"
          />

          <button
            className="bg-transparent border-none text-white cursor-pointer text-lg"
            onClick={() => setShowPassword(!showPassword)}
            type="button"
          >
            {showPassword ? <FaEyeSlash /> : <FaEye />}
          </button>

        </div>

        {erro && <p className="mt-4 text-center text-sm font-bold text-red-200">{erro}</p>}

        <div className="mt-[15px] flex flex-wrap justify-between gap-x-3 gap-y-2 text-[13px]">

          <label>
            <input type="checkbox" />
            Lembrar
          </label>

          <Link to="/redefinir-senha" className="text-white no-underline">Esqueceu a senha?</Link>

        </div>

        <button
          className="mt-[25px] w-full py-3.5 rounded-lg bg-white text-brand text-[17px] font-bold cursor-pointer transition hover:-translate-y-0.5 active:scale-[0.98] [@media(max-width:480px)]:text-base"
          onClick={entrar}
          disabled={enviando}
        >
          {enviando ? "Entrando..." : "Entrar →"}
        </button>

        <p className="mt-[25px] text-center">
          Não tem uma conta?
          <Link to="/cadastro" className="text-white ml-[5px] font-bold">
            Cadastre-se.
          </Link>
        </p>

      </div>

    </div>
  );
}

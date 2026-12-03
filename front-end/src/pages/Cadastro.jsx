import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  FaUserCircle,
  FaUser,
  FaEnvelope,
  FaLock,
  FaEye,
  FaEyeSlash
} from "react-icons/fa";
import { registrar } from "../services/authService";

export default function Cadastro() {

  const [mostrarSenha, setMostrarSenha] = useState(false);
const [mostrarConfirmar, setMostrarConfirmar] = useState(false);

const [nome, setNome] = useState("");
const [email, setEmail] = useState("");
const [senha, setSenha] = useState("");
const [confirmarSenha, setConfirmarSenha] = useState("");
const [erro, setErro] = useState("");
const [enviando, setEnviando] = useState(false);
const navigate = useNavigate();

  const senhaValida = {
  caracteres: senha.length >= 8,
  maiuscula: /[A-Z]/.test(senha),
  minuscula: /[a-z]/.test(senha),
  numero: /[0-9]/.test(senha),
  especial: /[!@#$%^&*(),.?":{}|<>]/.test(senha),
};

const senhasIguais =
  senha !== "" &&
  confirmarSenha !== "" &&
  senha === confirmarSenha;

  const nomeValido = nome.trim().length >= 3;

const emailValido = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);

const formularioValido =
  nomeValido &&
  emailValido &&
  senhaValida.caracteres &&
  senhaValida.maiuscula &&
  senhaValida.minuscula &&
  senhaValida.numero &&
  senhaValida.especial &&
  senhasIguais;

  async function criarConta() {
    if (!formularioValido) return;
    setErro("");
    setEnviando(true);
    try {
      const response = await registrar(nome.trim(), email, senha, confirmarSenha);
      if (!response.ok) {
        const data = await response.json();
        const mensagem = data.detail || Object.values(data).flat().join(" ");
        setErro(mensagem || "Não foi possível criar a conta.");
        return;
      }
      navigate("/");
    } catch {
      setErro("Não foi possível conectar ao servidor.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="min-h-screen bg-brand-bg flex flex-col justify-center items-center p-5">

      <h1 className="text-brand-dark mb-[30px] text-3xl font-bold">AprovaApp</h1>

      <div className="w-full max-w-[360px] bg-brand p-5 sm:p-[35px] rounded-[15px] shadow-[0_5px_15px_rgba(0,0,0,0.2)] text-white">

        <FaUserCircle className="text-[70px] block mx-auto mb-[15px]" />

        <h2 className="text-center mb-[5px]">Criar conta</h2>

        <p className="text-center text-sm">Preencha os dados abaixo.</p>

        <label className="block mt-5 mb-1.5 text-sm">Nome</label>

        <div className="flex items-center bg-brand-light p-3 rounded-lg border-2 border-transparent focus-within:border-white">
          <FaUser className="shrink-0" />
          <input
            type="text"
            placeholder="Digite seu nome"
            value={nome}
            onChange={(e) => setNome(e.target.value)}
            className="border-none bg-transparent text-white min-w-0 flex-1 ml-2.5 outline-none placeholder:text-brand-placeholder"
          />
        </div>
        {nome !== "" && !nomeValido && (
          <p className="mt-1 text-sm text-invalid font-bold">
            O nome deve ter pelo menos 3 caracteres.
          </p>
        )}

        <label className="block mt-5 mb-1.5 text-sm">E-mail</label>

        <div className="flex items-center bg-brand-light p-3 rounded-lg border-2 border-transparent focus-within:border-white">
          <FaEnvelope className="shrink-0" />
          <input
            type="email"
            placeholder="Digite seu e-mail"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="border-none bg-transparent text-white min-w-0 flex-1 ml-2.5 outline-none placeholder:text-brand-placeholder"
          />
        </div>
        {email !== "" && !emailValido && (
          <p className="mt-1 text-sm text-invalid font-bold">
            Digite um e-mail válido.
          </p>
        )}

        <label className="block mt-5 mb-1.5 text-sm">Senha</label>

        <div className="flex items-center bg-brand-light p-3 rounded-lg border-2 border-transparent focus-within:border-white">
          <input
            type={mostrarSenha ? "text" : "password"}
            placeholder="Digite sua senha"
            value={senha}
            onChange={(e) => setSenha(e.target.value)}
            className="border-none bg-transparent text-white min-w-0 flex-1 ml-2.5 outline-none placeholder:text-brand-placeholder"
          />
          <button
            type="button"
            className="bg-transparent border-none text-white cursor-pointer text-lg"
            onClick={() => setMostrarSenha(!mostrarSenha)}
          >
            {mostrarSenha ? <FaEyeSlash/> : <FaEye/>}
          </button>
        </div>

        <label className="block mt-5 mb-1.5 text-sm">Confirmar senha</label>

        <div className="flex items-center bg-brand-light p-3 rounded-lg border-2 border-transparent focus-within:border-white">
          <FaLock className="shrink-0" />
          <input
            type={mostrarConfirmar ? "text" : "password"}
            placeholder="Confirme sua senha"
            value={confirmarSenha}
            onChange={(e) => setConfirmarSenha(e.target.value)}
            className="border-none bg-transparent text-white min-w-0 flex-1 ml-2.5 outline-none placeholder:text-brand-placeholder"
          />
          <button
            type="button"
            className="bg-transparent border-none text-white cursor-pointer text-lg"
            onClick={() => setMostrarConfirmar(!mostrarConfirmar)}
          >
            {mostrarConfirmar ? <FaEyeSlash/> : <FaEye/>}
          </button>
        </div>

        {confirmarSenha !== "" && (
          <p className={`font-bold ${senhasIguais ? "text-valid" : "text-invalid"}`}>
            {senhasIguais
              ? "✔ As senhas coincidem."
              : "✖ As senhas não coincidem."}
          </p>
        )}

        <div className="mt-[15px] text-[13px]">
          <p className="text-left font-bold">Sua senha deve conter:</p>
          <ul className="list-none pl-0 mt-2.5">
            <li className={`my-1.5 text-sm transition-colors duration-300 ${senha === "" ? "text-neutral" : senhaValida.caracteres ? "text-valid font-bold" : "text-invalid font-bold"}`}>
              {senha === "" ? "○" : senhaValida.caracteres ? "✔" : "✖"} Mínimo de 8 caracteres
            </li>
            <li className={`my-1.5 text-sm transition-colors duration-300 ${senha === "" ? "text-neutral" : senhaValida.maiuscula ? "text-valid font-bold" : "text-invalid font-bold"}`}>
              {senha === "" ? "○" : senhaValida.maiuscula ? "✔" : "✖"} Pelo menos uma letra maiúscula
            </li>
            <li className={`my-1.5 text-sm transition-colors duration-300 ${senha === "" ? "text-neutral" : senhaValida.minuscula ? "text-valid font-bold" : "text-invalid font-bold"}`}>
              {senha === "" ? "○" : senhaValida.minuscula ? "✔" : "✖"} Pelo menos uma letra minúscula
            </li>
            <li className={`my-1.5 text-sm transition-colors duration-300 ${senha === "" ? "text-neutral" : senhaValida.numero ? "text-valid font-bold" : "text-invalid font-bold"}`}>
              {senha === "" ? "○" : senhaValida.numero ? "✔" : "✖"} Pelo menos um número
            </li>
            <li className={`my-1.5 text-sm transition-colors duration-300 ${senha === "" ? "text-neutral" : senhaValida.especial ? "text-valid font-bold" : "text-invalid font-bold"}`}>
              {senha === "" ? "○" : senhaValida.especial ? "✔" : "✖"} Pelo menos um caractere especial
            </li>
          </ul>
        </div>

        {erro && <p className="mt-4 text-center text-sm font-bold text-red-200">{erro}</p>}

        <button
          className="mt-[25px] w-full py-3.5 rounded-lg bg-white text-brand text-[17px] font-bold cursor-pointer transition hover:-translate-y-0.5 active:scale-[0.98] disabled:opacity-60"
          type="button"
          disabled={!formularioValido || enviando}
          onClick={criarConta}
        >
          {enviando ? "Criando..." : "Criar Conta"}
        </button>

        <p className="mt-[25px] text-center">
          Já possui uma conta?
          <Link to="/" className="text-white ml-[5px] font-bold">
            Entrar
          </Link>
        </p>

      </div>

    </div>
  );
}

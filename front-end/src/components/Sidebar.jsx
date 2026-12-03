import { useId, useState } from "react";
import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  Menu,
  X,
  ClipboardList,
  FileCheck,
  FileText,
  User,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const menu = [
  {
    nome: "Painel",
    rota: "/painel",
    icone: <LayoutDashboard size={20} color="#005CB9" />,
  },
  {
    nome: "Exercícios",
    rota: "/exercicios",
    icone: <ClipboardList size={20} color="#8B5CF6" />,
  },
  {
    nome: "Simulados",
    rota: "/simulado",
    icone: <FileCheck size={20} color="#10B981" />,
  },
  {
    nome: "Provas",
    rota: "/provas",
    icone: <FileText size={20} color="#06B6D4" />,
  },
  {
    nome: "Perfil",
    rota: "/perfil",
    icone: <User size={20} color="#005CB9" />,
  },
];

export default function Sidebar() {
  const { user } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuId = useId();

  return (
    <aside className="flex flex-col justify-between border-b border-brand-border bg-white lg:sticky lg:top-0 lg:h-dvh lg:w-64 lg:shrink-0 lg:self-start lg:overflow-y-auto lg:border-b-0 lg:border-r">

      <div>

        <div className="flex items-center justify-between gap-3 px-4 py-3 sm:px-6 lg:px-8 lg:pb-8 lg:pt-10">
          <p className="text-2xl font-extrabold text-brand tracking-tight lg:text-4xl">
            AprovaApp
          </p>
          <button
            type="button"
            aria-expanded={menuOpen}
            aria-controls={menuId}
            onClick={() => setMenuOpen(open => !open)}
            className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-brand-border px-3 text-sm font-semibold text-brand lg:hidden"
          >
            {menuOpen ? <X size={20} aria-hidden="true" /> : <Menu size={20} aria-hidden="true" />}
            Menu
          </button>
        </div>

        <nav
          id={menuId}
          aria-label="Navegação principal"
          className={`${menuOpen ? "grid" : "hidden"} grid-cols-2 gap-2 px-4 pb-4 sm:px-6 lg:grid lg:grid-cols-1 lg:px-5`}
        >

          {menu.map((item) => (
              <NavLink
                key={item.nome}
                to={item.rota}
                onClick={() => setMenuOpen(false)}
                className={({ isActive }) =>
                  `flex min-h-11 items-center gap-2 px-2 py-2 rounded-2xl [&>svg]:shrink-0 lg:gap-4 lg:px-5 lg:py-4 transition-all duration-300
                  ${
                    isActive
                      ? "bg-brand-soft text-brand font-semibold border-l-4 border-brand shadow-sm"
                      : "text-[#005CB9] hover:text-[#004FA8]"
                  }`
                }
              >
                {item.icone}

                <span className="min-w-0 break-words text-sm font-medium lg:text-[15px]">
                  {item.nome}
                </span>
              </NavLink>
            ))}

        </nav>

      </div>

      <div className="hidden border-t border-brand-border p-6 lg:block">

        <div className="flex items-center gap-4">

          <div className="w-14 h-14 shrink-0 rounded-full bg-brand-soft flex items-center justify-center">
            <User className="text-brand" size={24} />
          </div>

          <div>

            <p className="break-all font-semibold text-brand-text">
              {user?.nome || user?.email || "Visitante"}
            </p>

            <span className="text-sm text-brand-muted">
              {user ? "" : "Faça login para continuar"}
            </span>

          </div>

        </div>

      </div>

    </aside>
  );
}

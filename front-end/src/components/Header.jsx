import { useEffect, useRef, useState } from "react";
import { Bell, LogOut, Settings, UserRound } from "lucide-react";
import { NavLink } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import Input from "./Input";
import NotificationPanel from "./NotificationPanel";
import SettingsPanel from "./SettingsPanel";

export default function Header() {
  const { logout } = useAuth();
  const [openPanel, setOpenPanel] = useState(null);
  const [loggingOut, setLoggingOut] = useState(false);
  const logoutInProgress = useRef(false);
  const notificationsRef = useRef(null);
  const settingsRef = useRef(null);

  async function handleLogout() {
    if (logoutInProgress.current) return;
    logoutInProgress.current = true;
    setLoggingOut(true);
    try {
      await logout();
    } finally {
      logoutInProgress.current = false;
      setLoggingOut(false);
    }
  }

  useEffect(() => {
    if (!openPanel) return undefined;

    function handlePointerDown(event) {
      const clickedNotifications = notificationsRef.current?.contains(event.target);
      const clickedSettings = settingsRef.current?.contains(event.target);
      if (!clickedNotifications && !clickedSettings) {
        setOpenPanel(null);
      }
    }

    function handleKeyDown(event) {
      if (event.key === "Escape") setOpenPanel(null);
    }

    document.addEventListener("pointerdown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("pointerdown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [openPanel]);

  return (
    <header className="relative flex flex-col gap-3 rounded-3xl border border-brand-border bg-white px-3 py-3 shadow-sm sm:px-5 sm:py-4 md:flex-row md:items-center md:justify-between">

      <div className="w-full min-w-0 md:max-w-xl">
        <Input
          icon
          placeholder="Pesquisar..."
        />
      </div>

      <div className="flex shrink-0 items-center justify-between gap-2 sm:justify-end sm:gap-4">

        <div className="md:relative" ref={notificationsRef}>
          <button
            type="button"
            title="Notificações"
            aria-label="Notificações"
            aria-expanded={openPanel === "notifications"}
            aria-controls="header-notifications"
            onClick={() => setOpenPanel((current) => current === "notifications" ? null : "notifications")}
            className="w-11 h-11 rounded-2xl bg-brand-bg border border-brand-border flex items-center justify-center text-brand-muted hover:bg-brand-soft hover:text-brand focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2 transition-all duration-300"
          >
            <Bell size={20} />
          </button>
          {openPanel === "notifications" && (
            <NotificationPanel
              id="header-notifications"
              onClose={() => setOpenPanel(null)}
            />
          )}
        </div>

        <NavLink
          to="/perfil"
          title="Perfil"
          aria-label="Perfil"
          className={({ isActive }) =>
            `w-11 h-11 rounded-2xl border flex items-center justify-center transition-all duration-300 ${
              isActive
                ? "bg-brand-soft border-brand text-brand"
                : "bg-brand-bg border-brand-border text-brand-muted hover:bg-brand-soft hover:text-brand"
            }`
          }
        >
          <UserRound size={20} />
        </NavLink>

        <div className="md:relative" ref={settingsRef}>
          <button
            type="button"
            title="Configurações"
            aria-label="Configurações"
            aria-expanded={openPanel === "settings"}
            aria-controls="header-settings"
            onClick={() => setOpenPanel((current) => current === "settings" ? null : "settings")}
            className="w-11 h-11 rounded-2xl bg-brand-bg border border-brand-border flex items-center justify-center text-brand-muted hover:bg-brand-soft hover:text-brand focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2 transition-all duration-300"
          >
            <Settings size={20} />
          </button>
          {openPanel === "settings" && (
            <SettingsPanel id="header-settings" />
          )}
        </div>

        <button
          type="button"
          onClick={handleLogout}
          title="Sair"
          aria-label="Sair"
          disabled={loggingOut}
          aria-busy={loggingOut}
          className="w-11 h-11 rounded-2xl bg-brand-bg border border-brand-border flex items-center justify-center text-brand-muted hover:border-red-200 hover:bg-red-50 hover:text-red-600 active:bg-red-100 active:text-red-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-500 focus-visible:ring-offset-2 disabled:cursor-wait disabled:opacity-60 transition-all duration-300"
        >
          <LogOut size={20} />
        </button>

      </div>

    </header>
  );
}

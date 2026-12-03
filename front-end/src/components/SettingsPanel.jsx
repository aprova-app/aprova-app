import {
  ArrowLeft,
  Accessibility,
  Bell,
  Check,
  ChevronRight,
  Contrast,
  LockKeyhole,
  Moon,
  Sun,
  Target,
  Type,
  Trash2,
} from "lucide-react";
import { useState } from "react";
import { getThemePreference, saveThemePreference } from "../services/themePreference";
import { getTextSizePreference, saveTextSizePreference } from "../services/textSizePreference";
import { getHighContrastPreference, saveHighContrastPreference } from "../services/contrastPreference";

const settingsOptions = [
  { label: "Meta diária de estudos", icon: Target },
  { label: "Tema da aplicação", icon: Moon },
  { label: "Notificações", icon: Bell },
  { label: "Acessibilidade", icon: Accessibility },
  { label: "Preferências de privacidade", icon: LockKeyhole },
];

export default function SettingsPanel({ id }) {
  const [activeSetting, setActiveSetting] = useState(null);
  const [theme, setTheme] = useState(getThemePreference);
  const [textSize, setTextSize] = useState(getTextSizePreference);
  const [highContrast, setHighContrast] = useState(getHighContrastPreference);

  function chooseTheme(nextTheme) {
    saveThemePreference(nextTheme);
    setTheme(nextTheme);
  }

  function chooseTextSize(nextSize) {
    saveTextSizePreference(nextSize);
    setTextSize(nextSize);
  }

  function toggleHighContrast() {
    const nextValue = !highContrast;
    saveHighContrastPreference(nextValue);
    setHighContrast(nextValue);
  }

  const activeSettingTitle = {
    theme: "Tema da aplicação",
    accessibility: "Acessibilidade",
  }[activeSetting];

  return (
    <section
      id={id}
      aria-labelledby={`${id}-title`}
      className="absolute inset-x-0 top-full z-50 mt-3 max-h-[55dvh] overflow-y-auto md:left-auto md:right-0 md:w-[24rem] rounded-2xl border border-brand-border bg-white shadow-lg"
    >
      <div className="border-b border-brand-border px-5 py-4">
        {activeSetting ? (
          <div className="flex items-start gap-3">
            <button
              type="button"
              onClick={() => setActiveSetting(null)}
              aria-label="Voltar às configurações"
              className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl text-brand-muted transition hover:bg-brand-bg hover:text-brand focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
            >
              <ArrowLeft size={17} />
            </button>
            <div>
              <h2 id={`${id}-title`} className="text-base font-bold text-brand-text">
                {activeSettingTitle}
              </h2>
              <p className="mt-1 text-sm leading-5 text-brand-muted">
                {activeSetting === "theme"
                  ? "Escolha a aparência da aplicação."
                  : "Ajuste o tamanho do texto na aplicação."}
              </p>
            </div>
          </div>
        ) : (
          <>
            <h2 id={`${id}-title`} className="text-base font-bold text-brand-text">
              Configurações
            </h2>
            <p className="mt-1 text-sm leading-5 text-brand-muted">
              Preferências da sua conta e da aplicação.
            </p>
          </>
        )}
      </div>

      {activeSetting === "theme" ? (
        <div className="space-y-1 p-2" role="group" aria-label="Tema da aplicação">
          {[{ value: "light", label: "Claro", icon: Sun }, { value: "dark", label: "Escuro", icon: Moon }].map(({ value, label, icon: Icon }) => (
            <button
              key={value}
              type="button"
              aria-pressed={theme === value}
              onClick={() => chooseTheme(value)}
              className="flex min-h-11 w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-brand-text transition hover:bg-brand-bg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
            >
              <Icon size={18} className="shrink-0 text-brand-muted" aria-hidden="true" />
              <span className="min-w-0 flex-1 text-sm font-medium">{label}</span>
              {theme === value && <Check size={17} className="shrink-0 text-brand" aria-label="Selecionado" />}
            </button>
          ))}
        </div>
      ) : activeSetting === "accessibility" ? (
        <div className="space-y-1 p-2" aria-label="Opções de acessibilidade">
          <div className="space-y-1" role="group" aria-label="Tamanho do texto">
          {[
            { value: "default", label: "Padrão" },
            { value: "large", label: "Grande" },
          ].map(({ value, label }) => (
            <button
              key={value}
              type="button"
              aria-pressed={textSize === value}
              onClick={() => chooseTextSize(value)}
              className="flex min-h-11 w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-brand-text transition hover:bg-brand-bg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
            >
              <Type size={18} className="shrink-0 text-brand-muted" aria-hidden="true" />
              <span className="min-w-0 flex-1 text-sm font-medium">{label}</span>
              {textSize === value && <Check size={17} className="shrink-0 text-brand" aria-label="Selecionado" />}
            </button>
          ))}
          </div>
          <div className="flex items-center gap-3 rounded-xl px-3 py-3">
            <Contrast size={18} className="shrink-0 text-brand-muted" aria-hidden="true" />
            <span className="min-w-0 flex-1 text-sm font-medium text-brand-text">Alto contraste</span>
            <button
              type="button"
              role="switch"
              aria-label="Alto contraste"
              aria-checked={highContrast}
              onClick={toggleHighContrast}
              className={`relative h-6 w-11 shrink-0 rounded-full transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2 ${highContrast ? "bg-brand" : "bg-gray-300"}`}
            >
              <span
                aria-hidden="true"
                className={`absolute left-0.5 top-0.5 h-5 w-5 rounded-full bg-white shadow transition-transform ${highContrast ? "translate-x-5" : "translate-x-0"}`}
              />
            </button>
          </div>
        </div>
      ) : (
        <ul className="p-2" aria-label="Opções de configuração">
          {settingsOptions.map(({ label, icon: Icon }) => (
            <li key={label}>
              {label === "Tema da aplicação" || label === "Acessibilidade" ? (
                <button
                  type="button"
                  onClick={() => setActiveSetting(label === "Tema da aplicação" ? "theme" : "accessibility")}
                  className="flex min-h-11 w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-brand-text transition hover:bg-brand-bg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
                >
                  <Icon size={18} className="shrink-0 text-brand-muted" aria-hidden="true" />
                  <span className="min-w-0 flex-1 text-sm font-medium">{label}</span>
                  <ChevronRight size={16} className="shrink-0 text-brand-muted" aria-hidden="true" />
                </button>
              ) : (
                <div className="flex min-h-11 items-center gap-3 rounded-xl px-3 py-2.5 text-brand-text">
                  <Icon size={18} className="shrink-0 text-brand-muted" aria-hidden="true" />
                  <span className="min-w-0 flex-1 text-sm font-medium">{label}</span>
                  <ChevronRight size={16} className="shrink-0 text-brand-muted" aria-hidden="true" />
                </div>
              )}
            </li>
          ))}
          <li>
            <div
              aria-disabled="true"
              title="Funcionalidade ainda não disponível"
              className="flex min-h-11 cursor-not-allowed items-center gap-3 rounded-xl px-3 py-2.5 text-red-600 opacity-75"
            >
              <Trash2 size={18} className="shrink-0" aria-hidden="true" />
              <span className="min-w-0 flex-1 text-sm font-medium">Excluir conta</span>
              <span className="text-xs font-medium">Em breve</span>
            </div>
          </li>
        </ul>
      )}
    </section>
  );
}
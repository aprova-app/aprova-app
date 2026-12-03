const THEME_STORAGE_KEY = "aprovaapp.theme";
const AVAILABLE_THEMES = new Set(["light", "dark"]);

export function getThemePreference() {
  try {
    const storedTheme = window.localStorage.getItem(THEME_STORAGE_KEY);
    return AVAILABLE_THEMES.has(storedTheme) ? storedTheme : "light";
  } catch {
    return "light";
  }
}

export function applyTheme(theme) {
  const validTheme = AVAILABLE_THEMES.has(theme) ? theme : "light";
  document.documentElement.dataset.theme = validTheme;
}

export function saveThemePreference(theme) {
  if (!AVAILABLE_THEMES.has(theme)) return;

  applyTheme(theme);
  try {
    window.localStorage.setItem(THEME_STORAGE_KEY, theme);
  } catch {
    // O tema continua aplicado quando o armazenamento esta indisponivel.
  }
}

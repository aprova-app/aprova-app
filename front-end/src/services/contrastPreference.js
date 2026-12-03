const HIGH_CONTRAST_STORAGE_KEY = "aprovaapp.highContrast";

export function getHighContrastPreference() {
  try {
    return window.localStorage.getItem(HIGH_CONTRAST_STORAGE_KEY) === "true";
  } catch {
    return false;
  }
}

export function applyHighContrast(enabled) {
  document.documentElement.dataset.highContrast = String(Boolean(enabled));
}

export function saveHighContrastPreference(enabled) {
  const value = Boolean(enabled);
  applyHighContrast(value);
  try {
    window.localStorage.setItem(HIGH_CONTRAST_STORAGE_KEY, String(value));
  } catch {
    // Keep the selection active for the current page when storage is unavailable.
  }
}
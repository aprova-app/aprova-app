const TEXT_SIZE_STORAGE_KEY = "aprovaapp.textSize";
const AVAILABLE_TEXT_SIZES = new Set(["default", "large"]);

export function getTextSizePreference() {
  try {
    const storedSize = window.localStorage.getItem(TEXT_SIZE_STORAGE_KEY);
    return AVAILABLE_TEXT_SIZES.has(storedSize) ? storedSize : "default";
  } catch {
    return "default";
  }
}

export function applyTextSize(size) {
  const validSize = AVAILABLE_TEXT_SIZES.has(size) ? size : "default";
  document.documentElement.dataset.textSize = validSize;
}

export function saveTextSizePreference(size) {
  if (!AVAILABLE_TEXT_SIZES.has(size)) return;

  applyTextSize(size);
  try {
    window.localStorage.setItem(TEXT_SIZE_STORAGE_KEY, size);
  } catch {
    // The preference remains active for the current page when storage is unavailable.
  }
}
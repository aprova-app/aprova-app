import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'
import { applyTheme, getThemePreference } from './services/themePreference.js'
import { applyTextSize, getTextSizePreference } from './services/textSizePreference.js'
import { applyHighContrast, getHighContrastPreference } from './services/contrastPreference.js'

applyTheme(getThemePreference())
applyTextSize(getTextSizePreference())
applyHighContrast(getHighContrastPreference())

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
)

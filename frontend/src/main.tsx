import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
// Fonts are served from this site (no request to a third-party font server). OFL-1.1.
import '@fontsource-variable/inter'
import '@fontsource-variable/source-serif-4/opsz.css'
import './index.css'
import App from './App.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)

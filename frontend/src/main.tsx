import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
// Fonts are served from this site (no request to a third-party font server). OFL-1.1.
import '@fontsource-variable/commissioner'
import '@fontsource-variable/fira-code'
import '@fontsource-variable/geologica/full.css' // all axes, for the chunky CRSV/SHRP style
import './index.css'
import App from './App.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)

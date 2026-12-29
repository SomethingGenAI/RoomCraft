import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import Pilot from './studio/Pilot'
import { AccessGate } from './components/AccessGate'

const pilot = new URLSearchParams(location.search).has('studio')

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <AccessGate>
      {pilot ? <Pilot /> : <App />}
    </AccessGate>
  </StrictMode>,
)

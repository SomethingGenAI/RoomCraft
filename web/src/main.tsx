import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import { useCataloguePicks } from './demo/useLocalCatalogue'
import { useFurnishing } from './demo/useLocalFurnishing'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App useCatalogue={useCataloguePicks} usePlanner={useFurnishing} />
  </StrictMode>,
)

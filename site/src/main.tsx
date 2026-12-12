import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'

const root = document.getElementById('root')
if (!root) throw new Error('index.html has no <div id="root">, so there is nowhere to mount the app')

createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
)

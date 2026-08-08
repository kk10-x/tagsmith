import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import './styles.css'

// WaveSurfer aborts its in-flight audio fetch when an instance is destroyed —
// which React StrictMode triggers on its dev-only double-mount. That surfaces
// as a benign unhandled AbortError. Swallow only that specific case so the
// console stays clean; every other rejection propagates normally.
window.addEventListener('unhandledrejection', (e) => {
  if (e.reason && e.reason.name === 'AbortError') e.preventDefault()
})

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)

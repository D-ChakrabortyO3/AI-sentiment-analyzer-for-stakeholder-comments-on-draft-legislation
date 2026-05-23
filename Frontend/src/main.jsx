import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
//import App from './App.jsx'
import SentimaDashboard from './sentima-dashboard'
// render <SentimaDashboard /> instead of <App />

createRoot(document.getElementById('root')).render(
  <StrictMode>
    
      <SentimaDashboard />
  
  </StrictMode>
)




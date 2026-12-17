import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router'
import { AuthProvider } from './auth/AuthContext'
import ToastProvider from './toast/ToastProvider'
import './index.css'
import App from './App.jsx'

// Starts the app. BrowserRouter gives every page real URLs (/roster, /teams/3, ...), AuthProvider
// makes the logged-in user available to all of them, and ToastProvider lets any page flash a message.
createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <ToastProvider>
          <App />
        </ToastProvider>
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>,
)

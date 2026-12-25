import { QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router'
import App from './App.tsx'
import { ToastProvider } from './components/index.ts'
import './index.css'
import { queryClient } from './lib/queryClient.ts'
import { WorkspaceProvider } from './lib/workspaceStore.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <WorkspaceProvider>
        <ToastProvider>
          <BrowserRouter>
            <App />
          </BrowserRouter>
        </ToastProvider>
      </WorkspaceProvider>
    </QueryClientProvider>
  </StrictMode>,
)

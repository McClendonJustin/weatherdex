import { createContext, useContext } from 'react'

// The shared "show a message" box. ToastProvider fills it; components call useToast() to get the function.
export const ToastContext = createContext(() => {})

// const toast = useToast();  toast('Pikachu added to your roster')
export function useToast() {
  return useContext(ToastContext)
}

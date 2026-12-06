export const toast = (message: string) => window.dispatchEvent(new CustomEvent('examora:toast', { detail: message }))

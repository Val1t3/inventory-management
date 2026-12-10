import { ref, computed } from 'vue'

// Same key is read by the inline script in client/index.html (pre-paint). Keep both in sync.
const STORAGE_KEY = 'app-theme'

const readStoredTheme = () => {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    return stored === 'light' || stored === 'dark' ? stored : null
  } catch {
    // localStorage can throw (private mode, blocked storage): fall back to system preference
    return null
  }
}

const systemPrefersDark = () =>
  typeof window !== 'undefined' &&
  typeof window.matchMedia === 'function' &&
  window.matchMedia('(prefers-color-scheme: dark)').matches

// Stored choice wins; otherwise follow the OS preference
const theme = ref(readStoredTheme() || (systemPrefersDark() ? 'dark' : 'light'))

// CSS tokens in App.vue switch on this attribute
const applyTheme = (value) => {
  document.documentElement.setAttribute('data-theme', value)
}

// Re-assert the attribute at module load (the inline script already set it before first paint)
applyTheme(theme.value)

// While the user has not made an explicit choice, follow live OS theme changes.
// Once they toggle, the choice is persisted and the OS preference is ignored.
if (typeof window !== 'undefined' && typeof window.matchMedia === 'function') {
  window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', (event) => {
    if (readStoredTheme() === null) {
      theme.value = event.matches ? 'dark' : 'light'
      applyTheme(theme.value)
    }
  })
}

export function useTheme() {
  const setTheme = (value) => {
    if (value !== 'light' && value !== 'dark') return
    theme.value = value
    applyTheme(value)
    try {
      localStorage.setItem(STORAGE_KEY, value)
    } catch {
      // Persisting is best effort; the in-memory theme still applies for this session
    }
  }

  const toggleTheme = () => setTheme(theme.value === 'dark' ? 'light' : 'dark')

  return {
    theme,
    isDark: computed(() => theme.value === 'dark'),
    setTheme,
    toggleTheme
  }
}

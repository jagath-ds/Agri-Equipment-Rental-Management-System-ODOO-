import { createContext, useContext, useEffect, useState } from 'react';
import { STORAGE_KEYS } from '@/lib/storage';

const ThemeContext = createContext({ theme: 'light', toggleTheme: () => {} });

// Context provider toggling Tailwind dark mode class and persisting theme preference.
export function ThemeProvider({ children }) {
  const [theme, setTheme] = useState(() => {
    try {
      return window.localStorage.getItem(STORAGE_KEYS.THEME) === 'dark' ? 'dark' : 'light';
    } catch {
      return 'light';
    }
  });

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark');
    try {
      window.localStorage.setItem(STORAGE_KEYS.THEME, theme);
    } catch {
      // Ignore storage errors
    }
  }, [theme]);

  const toggleTheme = () => setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'));

  return <ThemeContext.Provider value={{ theme, toggleTheme }}>{children}</ThemeContext.Provider>;
}

// Hook returning { theme, toggleTheme } for light/dark mode controls.
export function useTheme() {
  return useContext(ThemeContext);
}

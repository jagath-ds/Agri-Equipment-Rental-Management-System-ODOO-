import { createContext, useCallback, useContext, useState } from 'react';
import { STORAGE_KEYS } from '@/lib/storage';
import en from './en.json';
import hi from './hi.json';

const DICTS = { en, hi };

function lookupKey(dict, path) {
  return path.split('.').reduce((acc, part) => (acc && acc[part] !== undefined ? acc[part] : undefined), dict);
}

function interpolate(str, vars) {
  if (typeof str !== 'string' || !vars) return str;
  return str.replace(/\{\{(\w+)\}\}/g, (_, key) => (vars[key] !== undefined ? String(vars[key]) : ''));
}

const I18nContext = createContext({
  lang: 'en',
  setLang: () => {},
  toggleLang: () => {},
  t: (key) => key,
});

// Lightweight EN/HI translation provider backed by simple JSON dictionaries.
export function I18nProvider({ children }) {
  const [lang, setLangState] = useState(() => {
    try {
      const saved = window.localStorage.getItem(STORAGE_KEYS.LANG);
      return saved === 'hi' || saved === 'en' ? saved : 'en';
    } catch {
      return 'en';
    }
  });

  const setLang = useCallback((next) => {
    const normalized = next === 'hi' ? 'hi' : 'en';
    setLangState(normalized);
    try {
      window.localStorage.setItem(STORAGE_KEYS.LANG, normalized);
    } catch {
      // Ignore storage errors
    }
  }, []);

  const toggleLang = useCallback(() => {
    setLang(lang === 'hi' ? 'en' : 'hi');
  }, [lang, setLang]);

  const t = useCallback(
    (key, vars) => {
      const value = lookupKey(DICTS[lang], key) ?? lookupKey(DICTS.en, key) ?? vars?.defaultValue ?? key;
      return interpolate(value, vars);
    },
    [lang]
  );

  return <I18nContext.Provider value={{ lang, setLang, toggleLang, t }}>{children}</I18nContext.Provider>;
}

// Hook returning { lang, setLang, toggleLang, t } for Hindi/English UI text.
export function useI18n() {
  return useContext(I18nContext);
}

// Display-only formatting helpers for UTC->IST timestamps and INR currency values.

/**
 * Formats an ISO UTC timestamp into Asia/Kolkata (IST) display text.
 * @param {string | null | undefined} utcIso
 * @param {'en' | 'hi'} [lang='en']
 * @returns {string}
 */
export function formatIST(utcIso, lang = 'en') {
  if (!utcIso) return '—';
  const date = new Date(utcIso);
  if (Number.isNaN(date.getTime())) return '—';
  return new Intl.DateTimeFormat(lang === 'hi' ? 'hi-IN' : 'en-IN', {
    timeZone: 'Asia/Kolkata',
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
  }).format(date);
}

/**
 * Formats an ISO UTC timestamp into IST date-only text.
 * @param {string | null | undefined} utcIso
 * @param {'en' | 'hi'} [lang='en']
 * @returns {string}
 */
export function formatISTDate(utcIso, lang = 'en') {
  if (!utcIso) return '—';
  const date = new Date(utcIso);
  if (Number.isNaN(date.getTime())) return '—';
  return new Intl.DateTimeFormat(lang === 'hi' ? 'hi-IN' : 'en-IN', {
    timeZone: 'Asia/Kolkata',
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  }).format(date);
}

/**
 * Formats a numeric currency value returned by the API as INR (no math performed).
 * @param {number | null | undefined} amount
 * @returns {string}
 */
export function formatINR(amount) {
  if (amount === null || amount === undefined || Number.isNaN(Number(amount))) return '—';
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: Number.isInteger(Number(amount)) ? 0 : 2,
    maximumFractionDigits: 2,
  }).format(Number(amount));
}

export function formatISTTime(iso, lang = 'en') {
  const date = new Date(iso);
  if (!iso || Number.isNaN(date.getTime())) return '—';
  return new Intl.DateTimeFormat(lang === 'hi' ? 'hi-IN' : 'en-IN', {
    timeZone: 'Asia/Kolkata',
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
  }).format(date);
}

export function istDay(daysAhead = 0) {
  const day = new Date(Date.now() + daysAhead * 24 * 60 * 60 * 1000);
  return new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Kolkata',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(day);
}

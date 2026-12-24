import en from './en.json';
import hi from './hi.json';

export type Locale = 'hi' | 'en';
export type Translations = typeof en;

export const translations: Record<Locale, Translations> = {
  hi,
  en,
};

export type AppErrorCode = keyof typeof en.errors;

export function getErrorMessage(code: string | undefined, locale: Locale = 'hi'): string {
  const dict = translations[locale].errors as Record<string, string>;
  if (code && dict[code]) {
    return dict[code];
  }
  return dict.UNKNOWN_ERROR;
}

export function formatPaiseToINR(paise: number): string {
  const rupees = paise / 100;
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: paise % 100 === 0 ? 0 : 2,
  }).format(rupees);
}

export function formatUtcToIstTime(isoUtc: string): string {
  return new Intl.DateTimeFormat('en-IN', {
    timeZone: 'Asia/Kolkata',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).format(new Date(isoUtc));
}

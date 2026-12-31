import type { Cover, ScholarshipType, StudyLevel } from "./api";

const MONTHS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];

export const TYPE_LABELS: Record<ScholarshipType, string> = {
  excellence: "Excellence",
  need_based: "Critères sociaux",
  partial: "Partielle",
  mobility: "Mobilité",
  assistantship: "Assistanat",
  other: "Autre",
};

export const LEVEL_LABELS: Record<StudyLevel, string> = {
  licence_1: "Licence 1",
  licence_2: "Licence 2",
  licence_3: "Licence 3",
  master: "Master",
  integrated_master_phd: "Master-doctorat",
};

export const DOMAIN_LABELS: Record<string, string> = {
  "informatique-ia": "Informatique et IA",
  ingenierie: "Ingénierie",
  sante: "Santé",
  agronomie: "Agronomie",
  "economie-gestion": "Économie et gestion",
  "lettres-langues": "Lettres et langues",
};

export const COUNTRY_NAMES: Record<string, string> = {
  BE: "Belgique",
  BJ: "Bénin",
  CA: "Canada",
  CH: "Suisse",
  CI: "Côte d'Ivoire",
  DE: "Allemagne",
  EE: "Estonie",
  ES: "Espagne",
  FI: "Finlande",
  FR: "France",
  IT: "Italie",
  MA: "Maroc",
  PT: "Portugal",
  RW: "Rwanda",
  SN: "Sénégal",
  TR: "Türkiye",
  ZA: "Afrique du Sud",
};

export function countryList(codes: string[]): string {
  return codes.map((c) => COUNTRY_NAMES[c] ?? c).join(", ");
}

export function isFullCover(covers: Cover[]): boolean {
  return ["tuition", "stipend", "travel", "insurance", "housing"].every((c) => covers.includes(c as Cover));
}

export type DeadlineTone = "urgent" | "soon" | "later" | "closed";

export interface DeadlineBadge {
  label: string;
  tone: DeadlineTone;
}

/** Days left before the deadline, counted in calendar days in the given time zone. */
export function daysLeft(deadlineIso: string, now: Date, timeZone = "Africa/Porto-Novo"): number {
  const day = (d: Date) => {
    const parts = new Intl.DateTimeFormat("en-CA", {
      timeZone,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).format(d);
    return Date.parse(`${parts}T00:00:00Z`);
  };
  return Math.round((day(new Date(deadlineIso)) - day(now)) / 86_400_000);
}

/** "J-22 · 20 janv." — red up to 14 days, orange up to 30. */
export function deadlineBadge(deadlineIso: string | null, now: Date, timeZone = "Africa/Porto-Novo"): DeadlineBadge | null {
  if (!deadlineIso) return null;
  const deadline = new Date(deadlineIso);
  if (deadline.getTime() <= now.getTime()) return { label: "Close", tone: "closed" };
  const days = daysLeft(deadlineIso, now, timeZone);
  const local = new Intl.DateTimeFormat("en-CA", { timeZone, month: "numeric", day: "numeric" })
    .formatToParts(deadline)
    .reduce<Record<string, string>>((acc, p) => ({ ...acc, [p.type]: p.value }), {});
  const dayNumber = Number(local.day);
  const date = `${dayNumber === 1 ? "1er" : dayNumber} ${MONTHS[Number(local.month) - 1]}`;
  const tone: DeadlineTone = days <= 14 ? "urgent" : days <= 30 ? "soon" : "later";
  return { label: days === 0 ? `Aujourd'hui · ${date}` : `J-${days} · ${date}`, tone };
}

/** "28 nov. 2026" */
export function shortDate(iso: string, timeZone = "Africa/Porto-Novo"): string {
  const parts = new Intl.DateTimeFormat("en-CA", { timeZone, year: "numeric", month: "numeric", day: "numeric" })
    .formatToParts(new Date(iso))
    .reduce<Record<string, string>>((acc, p) => ({ ...acc, [p.type]: p.value }), {});
  const day = Number(parts.day);
  return `${day === 1 ? "1er" : day} ${MONTHS[Number(parts.month) - 1]} ${parts.year}`;
}

/** "4 janv." for a date-only value such as opens_at ("2027-01-04"). */
export function dayMonth(isoDate: string): string {
  const [, month, day] = isoDate.slice(0, 10).split("-").map(Number);
  return `${day === 1 ? "1er" : day} ${MONTHS[month - 1]}`;
}

const PERIOD_SUFFIX = { month: "/mois", year: "/an", total: " au total" } as const;

export const PERIOD_WORDS = { month: "par mois", year: "par an", total: "au total" } as const;

/** "1 400 €/mois" — null when the amount is not published. */
export function amountLabel(
  amount: number | null,
  currency: string | null,
  period: "month" | "year" | "total" | null,
): string | null {
  if (amount === null || currency === null) return null;
  // useGrouping "always": "1 400 €" (fr-FR would otherwise write "1400 €").
  const money = new Intl.NumberFormat("fr-FR", {
    style: "currency",
    currency,
    maximumFractionDigits: 0,
    useGrouping: "always",
  }).format(amount);
  return period ? `${money}${PERIOD_SUFFIX[period]}` : money;
}

export const COVER_LABELS: Record<Cover, string> = {
  tuition: "Frais de scolarité",
  stipend: "Allocation de vie",
  travel: "Voyage",
  insurance: "Assurance",
  housing: "Logement",
};

export const LANGUAGE_NAMES: Record<string, string> = {
  fr: "Français",
  en: "Anglais",
  de: "Allemand",
  es: "Espagnol",
  pt: "Portugais",
  it: "Italien",
  tr: "Turc",
  zh: "Chinois",
  ar: "Arabe",
};

/** Criteria of the scholarship score, in display order, with their weight out of 100. */
export const SCHOLARSHIP_CRITERIA = [
  { key: "accessibility", label: "Accessibilité", weight: 35 },
  { key: "profile_fit", label: "Adéquation au profil", weight: 25 },
  { key: "recognition", label: "Reconnaissance", weight: 15 },
  { key: "value", label: "Valeur", weight: 15 },
  { key: "feasibility", label: "Faisabilité", weight: 10 },
] as const;

/** "18 janv. 2027 à 12 h 00" in the student's time zone. */
export function dateTime(iso: string, timeZone = "Africa/Porto-Novo"): string {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone,
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  })
    .formatToParts(new Date(iso))
    .reduce<Record<string, string>>((acc, p) => ({ ...acc, [p.type]: p.value }), {});
  return `${shortDate(iso, timeZone)} à ${Number(parts.hour)} h ${parts.minute}`;
}

/** "1,5" — French decimal comma, at most one decimal. */
export function points(value: number): string {
  return new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 1 }).format(value);
}

/** Host name of an official link, without "www.". */
export function hostName(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

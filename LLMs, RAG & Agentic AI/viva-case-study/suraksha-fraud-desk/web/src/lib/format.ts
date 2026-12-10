// Number formats. Rupees use Indian digit grouping (₹2,28,980), as Suraksha's finance team would write them.
const enIN = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 })

export const int = (x: number) => enIN.format(Math.round(x))
export const inr = (x: number) => `₹${enIN.format(Math.round(x))}`
export const pct = (x: number, d = 0) => `${(x * 100).toFixed(d)}%`
export const f3 = (x: number) => x.toFixed(3)
export const usd = (x: number) => `$${x.toFixed(2)}`
export const band = ([lo, hi]: readonly number[]) => `${lo.toFixed(2)}–${hi.toFixed(2)}`

export function ms(x: number) {
  if (x < 1) return `${x.toFixed(2)} ms`
  if (x < 1000) return `${Math.round(x)} ms`
  return `${(x / 1000).toFixed(1)} s`
}

// short rupee labels for chart axes: ₹300, ₹10k, ₹1L
export function inrShort(x: number) {
  if (x >= 1e5) return `₹${+(x / 1e5).toFixed(1)}L`
  if (x >= 1e3) return `₹${+(x / 1e3).toFixed(1)}k`
  return `₹${Math.round(x)}`
}

// client components get a format by name, because a function cannot cross from a server component
export const FORMATS = {
  int,
  inr,
  pct: (x: number) => pct(x),
  pct1: (x: number) => pct(x, 1),
  f3,
} as const
export type FormatName = keyof typeof FORMATS

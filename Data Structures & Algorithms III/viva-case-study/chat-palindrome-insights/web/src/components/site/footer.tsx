import { Logo } from "./logo"

const COLUMNS = [
  {
    title: "References",
    links: [
      { label: "Manacher, J. ACM 22(3), 1975", href: "https://doi.org/10.1145/321892.321896" },
      { label: "CP-Algorithms: Manacher's algorithm", href: "https://cp-algorithms.com/string/manacher.html" },
      { label: "EERTREE (palindromic tree), 2018", href: "https://arxiv.org/abs/1506.04862" },
      { label: "Unicode text segmentation (UAX #29)", href: "https://www.unicode.org/reports/tr29/" },
    ],
  },
  {
    title: "In the project folder",
    links: [
      { label: "docs/report.md", mono: true },
      { label: "docs/VIVA.md", mono: true },
      { label: "palindrome/manacher.py", mono: true },
      { label: "python3.12 run_all.py", mono: true },
    ],
  },
] as { title: string; links: { label: string; href?: string; mono?: boolean }[] }[]

export function Footer() {
  return (
    <footer className="border-t bg-subtle">
      <div className="section grid gap-12 py-16 md:grid-cols-[1.4fr_repeat(2,1fr)]">
        <div className="grid content-start gap-4">
          <Logo />
          <p className="max-w-sm text-sm leading-relaxed text-muted-foreground">
            Case Study 31, Data Structures and Algorithm III. Anshuman Atrey, B.Tech CSE 2024–28. Project viva on 11 December 2026.
          </p>
        </div>
        {COLUMNS.map((c) => (
          <div key={c.title} className="grid content-start gap-3">
            <h3 className="text-sm font-medium">{c.title}</h3>
            <ul className="grid gap-2.5 text-sm text-muted-foreground">
              {c.links.map((l) => (
                <li key={l.label}>
                  {l.href ? <a href={l.href} target="_blank" rel="noreferrer" className="transition-colors hover:text-foreground">{l.label}</a>
                    : <code className="font-mono text-xs">{l.label}</code>}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="section flex flex-wrap items-center justify-between gap-3 border-t py-6 text-xs text-muted-foreground">
        <span>The analyser and the stepper run the same algorithm as the Python code, in your browser; a test checks they agree on 4,000 cases.</span>
        <span>Icons by Phosphor. Charts by Recharts.</span>
      </div>
    </footer>
  )
}

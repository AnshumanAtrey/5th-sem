// Server-rendered evidence panels: the measured benchmark table, the test results, the demo-chat insights.
import { CheckCircleIcon, XCircleIcon } from "@phosphor-icons/react/ssr"
import { Highlight } from "@/components/highlight"
import { benchPoint, chat, int, ms, testReport, type TestRow } from "@/lib/data"

const KINDS = { worst: "aaaa…", laugh: "hahaha…", random: "random letters" } as const

export function BenchTable() {
  const rows: { n: number; kind: keyof typeof KINDS }[] = [
    { n: 1_000, kind: "worst" }, { n: 10_000, kind: "worst" }, { n: 1_000_000, kind: "worst" },
    { n: 10_000, kind: "laugh" }, { n: 1_000_000, kind: "laugh" }, { n: 1_000_000, kind: "random" },
  ]
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm tabular">
        <thead className="text-left text-xs text-muted-foreground">
          <tr className="border-b"><th className="py-2 pr-3 font-medium">n</th><th className="pr-3 font-medium">input</th>
            <th className="pr-3 text-right font-medium text-man">Manacher time</th><th className="pr-3 text-right font-medium text-man">comparisons</th>
            <th className="pr-3 text-right font-medium text-exp">expand time</th><th className="text-right font-medium text-exp">comparisons</th></tr>
        </thead>
        <tbody>
          {rows.map(({ n, kind }) => {
            const m = benchPoint("manacher", kind, n)
            const e = benchPoint("expand_around_centre", kind, n)
            return (
              <tr key={`${kind}${n}`} className="border-b border-dashed last:border-0">
                <td className="py-2 pr-3 font-mono">{int(n)}</td><td className="pr-3">{KINDS[kind]}</td>
                <td className="pr-3 text-right">{m ? ms(m.seconds) : "—"}</td><td className="pr-3 text-right font-mono">{m ? int(m.comparisons) : "—"}</td>
                <td className="pr-3 text-right">{e ? ms(e.seconds) : "not run"}</td><td className="text-right font-mono">{e ? int(e.comparisons) : "quadratic"}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

const FILES: Record<string, string> = {
  "tests/test_manacher.py": "The algorithm: odd and even, edges, ties, the radius table, the linear bound",
  "tests/test_rules.py": "The stated rule and the start/end mapping",
  "tests/test_crosscheck.py": "Random cross-checks against brute force and expand-around-centre",
  "tests/test_large.py": "Large inputs: 10⁶ characters",
  "tests/test_parity_js.py": "This website's JavaScript against the Python",
}

export function testsByFile() {
  const groups = new Map<string, TestRow[]>()
  for (const t of testReport.tests) {
    const file = t.id.split("::")[0]
    groups.set(file, [...(groups.get(file) ?? []), t])
  }
  return [...groups.entries()].map(([file, tests]) => ({ file, title: FILES[file] ?? file, tests }))
}

export function TestTable({ tests }: { tests: TestRow[] }) {
  return (
    <ul className="grid gap-1.5">
      {tests.map((t) => {
        const ok = t.outcome === "passed"
        const Icon = ok ? CheckCircleIcon : XCircleIcon
        return (
          <li key={t.id} className="grid grid-cols-[auto_1fr_auto] items-baseline gap-3 border-b border-dashed pb-1.5 text-sm last:border-0">
            <Icon weight="fill" className={ok ? "size-4 translate-y-0.5 text-good" : "size-4 translate-y-0.5 text-bad"} aria-label={t.outcome} />
            <span className="grid gap-0.5">
              <code className="font-mono text-xs text-foreground">{t.id.split("::")[1]}</code>
              <span className="text-muted-foreground">{t.doc}</span>
            </span>
            <span className="font-mono text-xs text-muted-foreground tabular">{ms(t.seconds)}</span>
          </li>
        )
      })}
    </ul>
  )
}

export function ChatTable() {
  const letters = chat.letters
  return (
    <div className="grid gap-4">
      <p className="text-sm text-muted-foreground">
        <strong className="font-medium text-foreground">{letters.with_palindrome} of {letters.messages}</strong> messages hold a palindrome of {letters.min_letters} or more letters
        (letters rule). The chat was written for this demonstration: English, Hinglish, Hindi and emoji; no real user data.
      </p>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-left text-xs text-muted-foreground">
            <tr className="border-b"><th className="py-2 pr-3 font-medium">message, palindrome marked</th><th className="pr-3 text-right font-medium">start, end</th>
              <th className="pr-3 text-right font-medium">letters</th><th className="text-right font-medium">exact rule</th></tr>
          </thead>
          <tbody>
            {letters.rows.map((r, i) => (
              <tr key={i} className="border-b border-dashed align-top last:border-0">
                <td className="py-2 pr-3"><Highlight text={r.message} start={r.start} end={r.end} /></td>
                <td className="pr-3 text-right font-mono text-xs tabular">{r.start}, {r.end}</td>
                <td className="pr-3 text-right font-mono text-xs tabular">{r.letters}</td>
                <td className="text-right font-mono text-xs whitespace-pre text-muted-foreground">&ldquo;{chat.exact.rows[i].palindrome}&rdquo;</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

import { Logo } from "./logo"

const COLUMNS = [
  {
    title: "Data",
    links: [
      { label: "Mendeley SMS phishing set (2022)", href: "https://data.mendeley.com/datasets/f45bkkt8pr/1" },
      { label: "ScamShield-IN (June 2026)", href: "https://huggingface.co/datasets/haxrits/ScamShield-IN" },
      { label: "Hinglish scam set (August 2026)", href: "https://huggingface.co/datasets/bolewara/hinglish-scam-text-dataset" },
    ],
  },
  {
    title: "Papers",
    links: [
      { label: "On the depth of LLM (large language model) cascades (2026)", href: "https://arxiv.org/abs/2605.06350" },
      { label: "FrugalGPT (2024)", href: "https://arxiv.org/abs/2305.05176" },
      { label: "SMS (short message service) phishing detection review (2026)", href: "https://arxiv.org/abs/2604.11429" },
      { label: "Johnny still receives spam SMS (2026)", href: "https://arxiv.org/abs/2609.01171" },
      { label: "SpaLLM-Guard", href: "https://arxiv.org/abs/2501.04985" },
    ],
  },
  {
    title: "In the project folder",
    links: [
      { label: "README.md", mono: true },
      { label: "docs/recommendation.md", mono: true },
      { label: "docs/case-answers.md", mono: true },
      { label: "python3.12 run_all.py --skip-llm", mono: true },
    ],
  },
] as { title: string; links: { label: string; href?: string; mono?: boolean }[] }[]

export function Footer() {
  return (
    <footer className="border-t bg-subtle">
      <div className="section grid gap-12 py-16 md:grid-cols-[1.2fr_repeat(3,1fr)]">
        <div className="grid content-start gap-4">
          <Logo />
          <p className="max-w-xs text-sm leading-relaxed text-muted-foreground">
            Case Study 71, LLMs (large language models), RAG (retrieval-augmented generation) and Agentic AI (artificial intelligence). Anshuman Atrey, B.Tech (Bachelor of Technology) CSE (Computer Science and Engineering) 2024–28. Viva on 10 December 2026.
          </p>
        </div>
        {COLUMNS.map((c) => (
          <div key={c.title} className="grid content-start gap-3">
            <h3 className="text-sm font-medium">{c.title}</h3>
            <ul className="grid gap-2.5 text-sm text-muted-foreground">
              {c.links.map((l) => (
                <li key={l.label}>
                  {l.href ? (
                    <a href={l.href} target="_blank" rel="noreferrer" className="transition-colors hover:text-foreground">{l.label}</a>
                  ) : (
                    <code className="font-mono text-xs">{l.label}</code>
                  )}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="section flex flex-wrap items-center justify-between gap-3 border-t py-6 text-xs text-muted-foreground">
        <span>Every Claude answer on this site is a recorded one. The page never calls the API (application programming interface), so no key is in the browser.</span>
        <span>Icons by Phosphor. Charts by Recharts.</span>
      </div>
    </footer>
  )
}

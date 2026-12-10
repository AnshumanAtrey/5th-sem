"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { AnimatePresence, motion } from "motion/react"
import { ListIcon, XIcon, ArrowRightIcon } from "@phosphor-icons/react/ssr"
import { cn } from "cn"
import { Button } from "@/components/ui/button"
import { Logo } from "./logo"
import { openEvidence } from "@/components/tasks/evidence"

const LINKS = [
  { href: "/#task-91-1", label: "91.1 Concepts" },
  { href: "/#task-91-2", label: "91.2 Accuracy" },
  { href: "/#task-91-3", label: "91.3 Cost" },
  { href: "/#task-91-4", label: "91.4 New scams" },
  { href: "/#task-91-5", label: "91.5 Choice" },
]

export function Navbar() {
  const [scrolled, setScrolled] = useState(false)
  const [open, setOpen] = useState(false)

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8)
    onScroll()
    window.addEventListener("scroll", onScroll, { passive: true })
    return () => window.removeEventListener("scroll", onScroll)
  }, [])

  return (
    <header
      className={cn(
        "sticky top-0 z-50 border-b transition-[background-color,border-color,backdrop-filter] duration-300",
        scrolled || open ? "border-border bg-background/80 backdrop-blur-xl" : "border-transparent bg-transparent",
      )}
    >
      <div className="section flex h-16 items-center justify-between gap-6">
        <Link href="/" className="rounded-md outline-none focus-visible:ring-3 focus-visible:ring-ring" aria-label="Suraksha Fraud Desk, home">
          <Logo />
        </Link>
        <nav aria-label="Sections" className="hidden items-center gap-1 lg:flex">
          {LINKS.map((l) => (
            <Link key={l.href} href={l.href} className="rounded-md px-3 py-1.5 text-sm text-muted-foreground transition-colors hover:bg-muted hover:text-foreground">
              {l.label}
            </Link>
          ))}
        </nav>
        <div className="flex items-center gap-2">
          <Button asChild variant="ghost" size="lg" className="hidden px-3 sm:inline-flex">
            <Link href="/explorer/">Explorer</Link>
          </Button>
          <Button asChild size="lg" className="rounded-full px-4">
            <Link href="/#lab" onClick={(e) => { if (location.pathname === "/") { e.preventDefault(); openEvidence("lab") } }}>
              Open the lab <ArrowRightIcon weight="bold" data-icon="inline-end" />
            </Link>
          </Button>
          <Button variant="ghost" size="icon-lg" className="lg:hidden" aria-expanded={open} aria-controls="mobile-nav"
            aria-label={open ? "Close the menu" : "Open the menu"} onClick={() => setOpen((v) => !v)}>
            {open ? <XIcon /> : <ListIcon />}
          </Button>
        </div>
      </div>
      <AnimatePresence>
        {open && (
          <motion.nav id="mobile-nav" aria-label="Sections" className="section grid gap-1 overflow-hidden pb-4 lg:hidden"
            initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2, ease: "easeOut" }}>
            {[...LINKS, { href: "/explorer/", label: "Explorer" }].map((l) => (
              <Link key={l.href} href={l.href} onClick={() => setOpen(false)} className="rounded-md px-3 py-2 text-sm hover:bg-muted">
                {l.label}
              </Link>
            ))}
          </motion.nav>
        )}
      </AnimatePresence>
    </header>
  )
}

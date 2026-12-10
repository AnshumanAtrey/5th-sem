"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { AnimatePresence, motion } from "motion/react"
import { ArrowRightIcon, ListIcon, XIcon } from "@phosphor-icons/react/ssr"
import { cn } from "cn"
import { Button } from "@/components/ui/button"
import { Logo } from "./logo"
import { openEvidence } from "@/components/tasks/evidence"

const LINKS = [
  { href: "/#problem", label: "1 Problem" },
  { href: "/#algorithm", label: "2 Algorithm" },
  { href: "/#complexity", label: "3 Complexity" },
  { href: "/#testing", label: "4 Testing" },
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
    <header className={cn("sticky top-0 z-50 border-b transition-[background-color,border-color,backdrop-filter] duration-300",
      scrolled || open ? "border-border bg-background/80 backdrop-blur-xl" : "border-transparent bg-transparent")}>
      <div className="section flex h-16 items-center justify-between gap-6">
        <Link href="/" className="rounded-md outline-none focus-visible:ring-3 focus-visible:ring-ring" aria-label="Chat Palindrome Insights, home">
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
          <Button asChild size="lg" className="rounded-full px-4">
            <Link href="/#stepper" onClick={(e) => { if (location.pathname === "/") { e.preventDefault(); openEvidence("stepper") } }}>
              Step through Manacher <ArrowRightIcon weight="bold" data-icon="inline-end" />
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
            {LINKS.map((l) => (
              <Link key={l.href} href={l.href} onClick={() => setOpen(false)} className="rounded-md px-3 py-2 text-sm hover:bg-muted">{l.label}</Link>
            ))}
          </motion.nav>
        )}
      </AnimatePresence>
    </header>
  )
}

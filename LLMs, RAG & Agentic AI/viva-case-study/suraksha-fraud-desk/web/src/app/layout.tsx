import type { Metadata } from "next"
import { Geist, Geist_Mono } from "next/font/google"
import { TooltipProvider } from "@/components/ui/tooltip"
import { Navbar } from "@/components/site/navbar"
import { Footer } from "@/components/site/footer"
import "./globals.css"

// latin-ext carries the rupee sign (U+20B9)
const geist = Geist({ variable: "--font-geist", subsets: ["latin", "latin-ext"] })
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin", "latin-ext"] })

export const metadata: Metadata = {
  title: { default: "Suraksha Fraud Desk · Case Study 71", template: "%s · Suraksha Fraud Desk" },
  description:
    "TF-IDF (term frequency–inverse document frequency) + logistic regression against Claude Haiku 5.5 and Opus 5.5 on 1,282 SMS (short message service texts), and the cascade that catches 2026's Indian scams for ₹1,781 a month.",
}

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${geist.variable} ${geistMono.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col">
        <TooltipProvider delayDuration={150}>
          <Navbar />
          <main className="flex-1">{children}</main>
          <Footer />
        </TooltipProvider>
      </body>
    </html>
  )
}

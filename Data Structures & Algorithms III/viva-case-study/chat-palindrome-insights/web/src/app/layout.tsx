import type { Metadata } from "next"
import { Geist, Geist_Mono } from "next/font/google"
import { TooltipProvider } from "@/components/ui/tooltip"
import { Navbar } from "@/components/site/navbar"
import { Footer } from "@/components/site/footer"
import "./globals.css"

const geist = Geist({ variable: "--font-geist", subsets: ["latin", "latin-ext"] })
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin", "latin-ext"] })

export const metadata: Metadata = {
  title: { default: "Chat Palindrome Insights · Case Study 31", template: "%s · Chat Palindrome Insights" },
  description:
    "The longest palindrome in a chat message, with its start and end positions, in O(n) time with Manacher's algorithm. DSA III Case Study 31.",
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

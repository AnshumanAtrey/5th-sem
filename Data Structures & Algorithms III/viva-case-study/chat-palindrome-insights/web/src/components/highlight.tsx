import { cn } from "cn"

/** The message with its palindrome marked, by code point (an emoji is one position, as in Python). */
export function Highlight({ text, start, end, className }: { text: string; start: number; end: number; className?: string }) {
  if (!text) return <span className="text-muted-foreground italic">(empty message)</span>
  if (start < 0) return <span className={className}>{text}</span>
  const chars = Array.from(text)
  return (
    <span className={cn("whitespace-pre-wrap break-words", className)}>
      {chars.slice(0, start).join("")}
      <mark className="rounded-[4px] bg-man/12 px-0.5 font-medium text-foreground ring-1 ring-man/35">{chars.slice(start, end + 1).join("")}</mark>
      {chars.slice(end + 1).join("")}
    </span>
  )
}

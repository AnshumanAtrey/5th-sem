import { ArrowsLeftRightIcon } from "@phosphor-icons/react/ssr"

export function Logo() {
  return (
    <span className="flex items-center gap-2.5">
      <span className="grid size-7 place-items-center rounded-lg bg-foreground text-background shadow-sm">
        <ArrowsLeftRightIcon weight="bold" className="size-4" />
      </span>
      <span className="text-[15px] font-semibold tracking-tight">
        Palindrome <span className="hidden font-normal text-muted-foreground sm:inline">Insights</span>
      </span>
    </span>
  )
}

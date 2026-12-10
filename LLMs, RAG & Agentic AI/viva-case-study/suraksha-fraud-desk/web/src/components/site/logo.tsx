import { ShieldCheckIcon } from "@phosphor-icons/react/ssr"

export function Logo() {
  return (
    <span className="flex items-center gap-2.5">
      <span className="grid size-7 place-items-center rounded-lg bg-foreground text-background shadow-sm">
        <ShieldCheckIcon weight="fill" className="size-4" />
      </span>
      <span className="text-[15px] font-semibold tracking-tight">
        Suraksha <span className="hidden font-normal text-muted-foreground sm:inline">Fraud Desk</span>
      </span>
    </span>
  )
}

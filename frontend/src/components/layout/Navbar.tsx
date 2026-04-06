"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";

export function Navbar() {
  return (
    <nav className="border-b border-white/10 bg-slate-950/80 backdrop-blur supports-[backdrop-filter]:bg-slate-950/60">
      <div className="mx-auto flex h-16 w-full max-w-6xl items-center justify-between px-4">
        <Link href="/" className="flex items-center gap-3">
          <span className="inline-flex h-9 w-9 items-center justify-center rounded-2xl bg-amber-400 text-sm font-black text-slate-950">
            N
          </span>
          <div>
            <div className="font-semibold tracking-[0.18em] text-slate-100 uppercase">NeuroAnim</div>
            <div className="text-xs text-slate-400">offline workflow studio</div>
          </div>
        </Link>

        <div className="flex items-center gap-4">
          <span className="hidden rounded-full border border-emerald-400/30 bg-emerald-400/10 px-3 py-1 text-xs font-medium text-emerald-200 sm:inline-flex">
            Auth disabled
          </span>
          <Link href="/dashboard">
            <Button variant="ghost" size="sm" className="text-slate-200 hover:bg-white/10 hover:text-white">
              Dashboard
            </Button>
          </Link>
          <Link href="/generate">
            <Button size="sm" className="bg-amber-400 text-slate-950 hover:bg-amber-300">
              New Workflow
            </Button>
          </Link>
        </div>
      </div>
    </nav>
  );
}

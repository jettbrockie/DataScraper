'use client'

import { useEffect, useState } from 'react'
import { useRouter, usePathname } from 'next/navigation'
import Link from 'next/link'
import { cn } from '@/lib/utils'
import type { OrgConfig } from '@/lib/types'
import {
  LayoutDashboard, Users, GitMerge, FileText, Settings,
  Trophy, ChevronRight, Menu, X, Zap
} from 'lucide-react'

const NAV_ITEMS = [
  { href: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { href: '/prospects', label: 'Prospects', icon: Users },
  { href: '/roster', label: 'Roster', icon: GitMerge },
  { href: '/reports', label: 'Reports', icon: FileText },
  { href: '/settings', label: 'Settings', icon: Settings },
]

const SPORT_ACCENT: Record<string, string> = {
  football: 'text-football-text',
  basketball: 'text-basketball-text',
  baseball: 'text-baseball-text',
}

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter()
  const pathname = usePathname()
  const [orgConfig, setOrgConfig] = useState<OrgConfig | null>(null)
  const [sidebarOpen, setSidebarOpen] = useState(false)

  useEffect(() => {
    try {
      const stored = localStorage.getItem('scouthq_org_config')
      if (stored) {
        const parsed = JSON.parse(stored)
        if (parsed?.id) {
          setOrgConfig(parsed)
          return
        }
      }
    } catch {
      localStorage.removeItem('scouthq_org_config')
    }
    router.replace('/onboarding')
  }, [router])

  if (!orgConfig) return null

  const accentClass = SPORT_ACCENT[orgConfig.sport] ?? 'text-primary'

  return (
    <div className="flex min-h-screen bg-background">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/60 z-20 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside className={cn(
        'fixed top-0 left-0 h-full w-60 bg-surface border-r border-border z-30',
        'flex flex-col transition-transform duration-300',
        'lg:translate-x-0',
        sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
      )}>
        {/* Logo */}
        <div className="px-5 py-5 border-b border-border flex items-center justify-between">
          <Link href="/dashboard" className="flex items-center gap-2">
            <Zap className="h-5 w-5 text-primary" />
            <span className="font-heading text-xl tracking-widest text-text-primary">
              SCOUT<span className="text-primary">HQ</span>
            </span>
          </Link>
          <button
            className="lg:hidden text-text-muted hover:text-text-primary"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Org context */}
        <div className="px-4 py-3 border-b border-border">
          <div className="flex items-center gap-2">
            <Trophy className={cn('h-4 w-4', accentClass)} />
            <div className="min-w-0">
              <p className="text-xs text-text-muted font-subheading uppercase tracking-wide truncate">
                {orgConfig.league ?? (orgConfig.division ?? orgConfig.orgType)}
              </p>
              <p className="text-sm text-text-primary font-subheading font-semibold truncate">
                {orgConfig.name}
              </p>
            </div>
          </div>
        </div>

        {/* Nav */}
        <nav className="flex-1 py-3 px-2 space-y-0.5 overflow-y-auto">
          {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
            const active = pathname === href || (href !== '/dashboard' && pathname.startsWith(href))
            return (
              <Link
                key={href}
                href={href}
                onClick={() => setSidebarOpen(false)}
                className={cn(
                  'flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-subheading font-medium transition-all duration-150',
                  active
                    ? 'bg-primary/10 text-primary'
                    : 'text-text-secondary hover:text-text-primary hover:bg-surface-elevated'
                )}
              >
                <Icon className="h-4 w-4 flex-shrink-0" />
                {label}
                {active && <ChevronRight className="h-3 w-3 ml-auto" />}
              </Link>
            )
          })}
        </nav>

        {/* Demo link */}
        <div className="px-3 py-3 border-t border-border">
          <Link
            href={`/demo/${orgConfig.league?.toLowerCase() ?? `college-${orgConfig.sport}`}`}
            className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs text-text-muted hover:text-primary hover:bg-surface-elevated transition-all font-subheading"
          >
            <Zap className="h-3 w-3" />
            View demo data
          </Link>
        </div>
      </aside>

      {/* Main */}
      <div className="flex-1 lg:ml-60 flex flex-col min-h-screen">
        {/* Mobile header */}
        <header className="lg:hidden sticky top-0 z-10 bg-surface border-b border-border px-4 py-3 flex items-center gap-3">
          <button
            onClick={() => setSidebarOpen(true)}
            className="text-text-muted hover:text-text-primary"
          >
            <Menu className="h-5 w-5" />
          </button>
          <span className="font-heading text-lg tracking-widest">
            SCOUT<span className="text-primary">HQ</span>
          </span>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-7xl w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  )
}

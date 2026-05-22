'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'
import { motion } from 'framer-motion'
import type { OrgConfig, Prospect, PipelineEntry } from '@/lib/types'
import { cn, formatCurrency } from '@/lib/utils'
import {
  Users, TrendingUp, Star, AlertCircle, ChevronRight,
  Plus, Activity, Target, DollarSign, Calendar
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'

const FADE_UP = {
  hidden: { opacity: 0, y: 16 },
  show: (i: number) => ({ opacity: 1, y: 0, transition: { delay: i * 0.08, duration: 0.35 } }),
}

const SPORT_COLORS: Record<string, string> = {
  football: 'text-football-text bg-football-bg border-football-border',
  basketball: 'text-basketball-text bg-basketball-bg border-basketball-border',
  baseball: 'text-baseball-text bg-baseball-bg border-baseball-border',
}

function StatCard({
  label, value, sub, icon: Icon, index, color
}: {
  label: string; value: string | number; sub?: string;
  icon: React.ElementType; index: number; color?: string
}) {
  return (
    <motion.div
      variants={FADE_UP}
      initial="hidden"
      animate="show"
      custom={index}
      className="bg-surface border border-border rounded-xl p-5 shadow-card"
    >
      <div className="flex items-start justify-between">
        <div>
          <p className="text-text-muted text-xs font-subheading uppercase tracking-wide mb-1">{label}</p>
          <p className={cn("text-2xl font-heading tracking-wide", color ?? 'text-text-primary')}>{value}</p>
          {sub && <p className="text-text-muted text-xs mt-1">{sub}</p>}
        </div>
        <div className="p-2 rounded-lg bg-surface-elevated">
          <Icon className={cn("h-5 w-5", color ?? 'text-primary')} />
        </div>
      </div>
    </motion.div>
  )
}

export default function DashboardPage() {
  const router = useRouter()
  const [orgConfig, setOrgConfig] = useState<OrgConfig | null>(null)
  const [prospects, setProspects] = useState<Prospect[]>([])
  const [pipeline, setPipeline] = useState<PipelineEntry[]>([])

  useEffect(() => {
    try {
      const stored = localStorage.getItem('scouthq_org_config')
      if (stored) setOrgConfig(JSON.parse(stored))
      const storedProspects = localStorage.getItem('scouthq_prospects')
      if (storedProspects) setProspects(JSON.parse(storedProspects))
      const storedPipeline = localStorage.getItem('scouthq_pipeline')
      if (storedPipeline) setPipeline(JSON.parse(storedPipeline))
    } catch {}
  }, [])

  if (!orgConfig) return null

  const isPro = orgConfig.orgType === 'pro'
  const sportColorClass = SPORT_COLORS[orgConfig.sport] ?? 'text-primary bg-surface border-border'

  const priorityProspects = prospects
    .filter(p => p.priority === 'high' || p.watchlistStatus === 'Priority Target')
    .slice(0, 5)

  const recentPipeline = pipeline.slice(0, 5)

  const capText = isPro && orgConfig.league === 'NFL'
    ? formatCurrency(orgConfig.budgetConfig.capSpace ?? 0)
    : isPro && orgConfig.league === 'NBA'
      ? formatCurrency(orgConfig.budgetConfig.capSpaceAmount ?? 0)
      : isPro && orgConfig.league === 'MLB'
        ? formatCurrency((orgConfig.budgetConfig.cbtThreshold ?? 0) - (orgConfig.budgetConfig.currentPayroll ?? 0))
        : `${orgConfig.budgetConfig.availableScholarships ?? 0} scholarships`

  return (
    <div className="space-y-6">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -8 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4"
      >
        <div>
          <h1 className="font-heading text-display-sm text-text-primary tracking-wide">
            DASHBOARD
          </h1>
          <div className="flex items-center gap-2 mt-1">
            <span className={cn('text-xs font-subheading font-semibold px-2 py-0.5 rounded border', sportColorClass)}>
              {orgConfig.league ?? orgConfig.division ?? 'College'}
            </span>
            <span className="text-text-muted text-sm">{orgConfig.name}</span>
          </div>
        </div>
        <Button
          onClick={() => router.push('/prospects')}
          size="sm"
          className="self-start sm:self-auto gap-2"
        >
          <Plus className="h-4 w-4" /> Add Prospect
        </Button>
      </motion.div>

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Total Prospects"
          value={prospects.length}
          sub="in watchlist"
          icon={Users}
          index={0}
        />
        <StatCard
          label="Pipeline Active"
          value={pipeline.filter(p => !['passed', 'signed'].includes(p.stage)).length}
          sub="in progress"
          icon={Activity}
          index={1}
          color="text-primary"
        />
        <StatCard
          label="Priority Targets"
          value={priorityProspects.length}
          sub="high priority"
          icon={Star}
          index={2}
          color="text-accent"
        />
        <StatCard
          label={isPro ? 'Cap / Budget' : 'Scholarships'}
          value={capText}
          sub={isPro ? 'available' : 'open'}
          icon={DollarSign}
          index={3}
          color="text-success"
        />
      </div>

      {/* Main content */}
      <div className="grid lg:grid-cols-2 gap-6">
        {/* Priority targets */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1, transition: { delay: 0.35 } }}
          className="bg-surface border border-border rounded-xl p-5"
        >
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-heading text-lg tracking-wide text-text-primary">PRIORITY TARGETS</h2>
            <Link href="/prospects" className="text-primary text-xs font-subheading hover:underline flex items-center gap-1">
              View all <ChevronRight className="h-3 w-3" />
            </Link>
          </div>
          {priorityProspects.length === 0 ? (
            <div className="text-center py-8">
              <Target className="h-8 w-8 text-text-muted mx-auto mb-2" />
              <p className="text-text-muted text-sm">No priority prospects yet.</p>
              <Button variant="outline" size="sm" className="mt-3" onClick={() => router.push('/prospects')}>
                Add Prospects
              </Button>
            </div>
          ) : (
            <div className="space-y-2">
              {priorityProspects.map((p, i) => (
                <motion.div
                  key={p.id}
                  variants={FADE_UP}
                  initial="hidden"
                  animate="show"
                  custom={i}
                  className="flex items-center gap-3 p-3 rounded-lg bg-surface-elevated border border-border hover:border-primary transition-all cursor-pointer group"
                  onClick={() => router.push(`/prospects/${p.id}`)}
                >
                  <div className="h-9 w-9 rounded-full bg-primary/10 flex items-center justify-center flex-shrink-0">
                    <span className="text-primary font-heading text-sm">
                      {p.name.charAt(0)}
                    </span>
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="text-text-primary font-subheading font-semibold text-sm truncate group-hover:text-primary transition-colors">
                      {p.name}
                    </p>
                    <p className="text-text-muted text-xs">{p.position} · {p.school ?? p.team ?? '—'}</p>
                  </div>
                  {p.watchlistStatus && (
                    <Badge variant="outline" className="text-xs flex-shrink-0">{p.watchlistStatus}</Badge>
                  )}
                  <ChevronRight className="h-4 w-4 text-text-muted group-hover:text-primary transition-colors" />
                </motion.div>
              ))}
            </div>
          )}
        </motion.div>

        {/* Pipeline */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1, transition: { delay: 0.4 } }}
          className="bg-surface border border-border rounded-xl p-5"
        >
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-heading text-lg tracking-wide text-text-primary">PIPELINE</h2>
            <Link href="/roster" className="text-primary text-xs font-subheading hover:underline flex items-center gap-1">
              View all <ChevronRight className="h-3 w-3" />
            </Link>
          </div>
          {recentPipeline.length === 0 ? (
            <div className="text-center py-8">
              <TrendingUp className="h-8 w-8 text-text-muted mx-auto mb-2" />
              <p className="text-text-muted text-sm">No pipeline entries yet.</p>
              <p className="text-text-muted text-xs mt-1">Add prospects to the kanban pipeline from the Roster page.</p>
            </div>
          ) : (
            <div className="space-y-2">
              {recentPipeline.map((entry, i) => (
                <motion.div
                  key={entry.id}
                  variants={FADE_UP}
                  initial="hidden"
                  animate="show"
                  custom={i}
                  className="flex items-center gap-3 p-3 rounded-lg bg-surface-elevated border border-border"
                >
                  <div className="min-w-0 flex-1">
                    <p className="text-text-primary font-subheading font-semibold text-sm truncate">
                      {entry.prospect.name}
                    </p>
                    <p className="text-text-muted text-xs">{entry.prospect.position}</p>
                  </div>
                  <Badge variant="outline" className="text-xs capitalize flex-shrink-0">
                    {entry.stage.replace('_', ' ')}
                  </Badge>
                </motion.div>
              ))}
            </div>
          )}
        </motion.div>
      </div>

      {/* Demo data callout */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1, transition: { delay: 0.5 } }}
        className="bg-surface-elevated border border-border rounded-xl p-5 flex flex-col sm:flex-row sm:items-center gap-4"
      >
        <AlertCircle className="h-6 w-6 text-accent flex-shrink-0" />
        <div className="flex-1">
          <p className="text-text-primary font-subheading font-semibold text-sm">Explore demo data</p>
          <p className="text-text-muted text-xs mt-0.5">
            See ScoutHQ in action with real scouting data for {orgConfig.name}.
          </p>
        </div>
        <Link href={`/demo/${orgConfig.league?.toLowerCase() ?? `college-${orgConfig.sport}`}`}>
          <Button variant="gold" size="sm" className="gap-2">
            View Demo <ChevronRight className="h-4 w-4" />
          </Button>
        </Link>
      </motion.div>
    </div>
  )
}

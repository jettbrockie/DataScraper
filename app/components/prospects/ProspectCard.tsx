'use client'

import { useState } from 'react'
import { motion } from 'framer-motion'
import { cn } from '@/lib/utils'
import type { Prospect, OrgConfig } from '@/lib/types'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Star, ChevronRight, Zap, AlertTriangle } from 'lucide-react'
import toast from 'react-hot-toast'

const WATCHLIST_COLORS: Record<string, string> = {
  'Priority Target': 'bg-red-500/10 text-red-400 border-red-500/30',
  'Hot Lead': 'bg-orange-500/10 text-orange-400 border-orange-500/30',
  'Offered': 'bg-blue-500/10 text-blue-400 border-blue-500/30',
  'Committed': 'bg-green-500/10 text-green-400 border-green-500/30',
  'Warm': 'bg-yellow-500/10 text-yellow-400 border-yellow-500/30',
  'Cold': 'bg-surface text-text-muted border-border',
  'Monitoring': 'bg-purple-500/10 text-purple-400 border-purple-500/30',
}

interface ProspectCardProps {
  prospect: Prospect
  orgConfig?: OrgConfig
  onAnalyze?: (prospect: Prospect) => void
  onViewDetail?: (prospect: Prospect) => void
  showStats?: boolean
}

export function ProspectCard({
  prospect,
  orgConfig,
  onAnalyze,
  onViewDetail,
  showStats = false,
}: ProspectCardProps) {
  const [analyzing, setAnalyzing] = useState(false)

  async function handleAnalyze() {
    if (!orgConfig || !onAnalyze) return
    setAnalyzing(true)
    try {
      onAnalyze(prospect)
    } finally {
      setAnalyzing(false)
    }
  }

  const watchlistColor = prospect.watchlistStatus
    ? (WATCHLIST_COLORS[prospect.watchlistStatus] ?? 'bg-surface border-border text-text-secondary')
    : ''

  const primaryStats = getPrimaryStats(prospect, orgConfig?.sport ?? prospect.sport)

  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.97 }}
      whileHover={{ y: -2 }}
      className="bg-surface border border-border rounded-xl p-4 hover:border-primary/40 hover:shadow-glow transition-all duration-200 cursor-pointer group"
      onClick={() => onViewDetail?.(prospect)}
    >
      {/* Header row */}
      <div className="flex items-start justify-between gap-2 mb-3">
        <div className="flex items-center gap-3 min-w-0">
          <div className="h-10 w-10 rounded-full bg-surface-elevated border border-border flex items-center justify-center flex-shrink-0">
            {prospect.imageUrl ? (
              <img src={prospect.imageUrl} alt={prospect.name} className="h-10 w-10 rounded-full object-cover" />
            ) : (
              <span className="font-heading text-base text-primary">
                {prospect.name.charAt(0)}
              </span>
            )}
          </div>
          <div className="min-w-0">
            <h3 className="font-subheading font-semibold text-text-primary text-sm truncate group-hover:text-primary transition-colors">
              {prospect.name}
            </h3>
            <p className="text-text-muted text-xs truncate">
              {prospect.position}
              {(prospect.school ?? prospect.team) && ` · ${prospect.school ?? prospect.team}`}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-1 flex-shrink-0">
          {prospect.priority === 'high' && (
            <Star className="h-4 w-4 text-accent fill-accent" />
          )}
          {prospect.watchlistStatus && (
            <Badge variant="outline" className={cn('text-xs', watchlistColor)}>
              {prospect.watchlistStatus}
            </Badge>
          )}
        </div>
      </div>

      {/* Attributes row */}
      <div className="flex flex-wrap gap-1.5 mb-3">
        {prospect.height && (
          <span className="text-xs px-2 py-0.5 bg-surface-elevated rounded border border-border text-text-secondary font-subheading">
            {prospect.height}
          </span>
        )}
        {prospect.weight != null && (
          <span className="text-xs px-2 py-0.5 bg-surface-elevated rounded border border-border text-text-secondary font-subheading">
            {prospect.weight} lbs
          </span>
        )}
        {prospect.age != null && (
          <span className="text-xs px-2 py-0.5 bg-surface-elevated rounded border border-border text-text-secondary font-subheading">
            Age {prospect.age}
          </span>
        )}
        {prospect.eligibilityRemaining != null && (
          <span className="text-xs px-2 py-0.5 bg-surface-elevated rounded border border-border text-text-secondary font-subheading">
            {prospect.eligibilityRemaining}yr elig
          </span>
        )}
        {prospect.transferPortalStatus && (
          <span className="text-xs px-2 py-0.5 bg-blue-500/10 rounded border border-blue-500/30 text-blue-400 font-subheading">
            Portal: {prospect.transferPortalStatus}
          </span>
        )}
        {prospect.minorLeagueLevel && (
          <span className="text-xs px-2 py-0.5 bg-baseball-bg rounded border border-baseball-border text-baseball-text font-subheading">
            {prospect.minorLeagueLevel}
          </span>
        )}
        {prospect.contractStatus === 'free_agent' && (
          <span className="text-xs px-2 py-0.5 bg-green-500/10 rounded border border-green-500/30 text-green-400 font-subheading">
            Free Agent
          </span>
        )}
      </div>

      {/* Key stats */}
      {showStats && primaryStats.length > 0 && (
        <div className="flex gap-3 mb-3 py-2 border-t border-border">
          {primaryStats.map(({ label, value }) => (
            <div key={label} className="text-center">
              <p className="text-text-primary font-heading text-base leading-none">{value}</p>
              <p className="text-text-muted text-xs font-subheading mt-0.5">{label}</p>
            </div>
          ))}
        </div>
      )}

      {/* Injury flag */}
      {prospect.currentInjury && (
        <div className="flex items-center gap-1.5 mb-3 py-1.5 px-2 bg-red-500/10 rounded border border-red-500/20">
          <AlertTriangle className="h-3 w-3 text-red-400 flex-shrink-0" />
          <p className="text-xs text-red-400 font-subheading truncate">{prospect.currentInjury}</p>
        </div>
      )}

      {/* Action row */}
      {(onAnalyze || onViewDetail) && (
        <div className="flex gap-2 mt-3 pt-3 border-t border-border" onClick={e => e.stopPropagation()}>
          {onViewDetail && (
            <Button
              variant="secondary"
              size="sm"
              className="flex-1 text-xs gap-1"
              onClick={() => onViewDetail(prospect)}
            >
              Profile <ChevronRight className="h-3 w-3" />
            </Button>
          )}
          {onAnalyze && (
            <Button
              variant="default"
              size="sm"
              className="flex-1 text-xs gap-1"
              isLoading={analyzing}
              onClick={handleAnalyze}
            >
              <Zap className="h-3 w-3" /> AI Fit
            </Button>
          )}
        </div>
      )}
    </motion.div>
  )
}

function getPrimaryStats(
  prospect: Prospect,
  sport: string
): { label: string; value: string }[] {
  if (sport === 'football' && prospect.nflStats) {
    const s = prospect.nflStats
    const stats = []
    if (s.passingYards != null) stats.push({ label: 'PYDs', value: s.passingYards.toLocaleString() })
    if (s.rushingYards != null) stats.push({ label: 'RYDs', value: s.rushingYards.toLocaleString() })
    if (s.receptions != null) stats.push({ label: 'REC', value: String(s.receptions) })
    if (s.tackles != null) stats.push({ label: 'TKL', value: String(s.tackles) })
    if (s.sacks != null) stats.push({ label: 'SCK', value: String(s.sacks) })
    return stats.slice(0, 3)
  }
  if (sport === 'basketball' && prospect.nbaStats) {
    const s = prospect.nbaStats
    const stats = []
    if (s.points != null) stats.push({ label: 'PPG', value: s.points.toFixed(1) })
    if (s.rebounds != null) stats.push({ label: 'RPG', value: s.rebounds.toFixed(1) })
    if (s.assists != null) stats.push({ label: 'APG', value: s.assists.toFixed(1) })
    return stats
  }
  if (sport === 'baseball' && prospect.mlbStats) {
    const s = prospect.mlbStats
    const stats = []
    if (s.avg != null) stats.push({ label: 'AVG', value: s.avg.toFixed(3) })
    if (s.ops != null) stats.push({ label: 'OPS', value: s.ops.toFixed(3) })
    if (s.era != null) stats.push({ label: 'ERA', value: s.era.toFixed(2) })
    if (s.war != null) stats.push({ label: 'WAR', value: s.war.toFixed(1) })
    return stats.slice(0, 3)
  }
  return []
}

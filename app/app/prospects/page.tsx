'use client'

import { useState, useEffect, useCallback } from 'react'
import { useRouter } from 'next/navigation'
import { motion, AnimatePresence } from 'framer-motion'
import type { Prospect, OrgConfig, FitAnalysis } from '@/lib/types'
import { ProspectCard } from '@/components/prospects/ProspectCard'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import {
  Search, Plus, Filter, X, Loader2, LayoutGrid, List
} from 'lucide-react'
import toast from 'react-hot-toast'

const POSITIONS: Record<string, string[]> = {
  football: ['QB', 'RB', 'WR', 'TE', 'OT', 'OG', 'C', 'DE', 'DT', 'LB', 'CB', 'S', 'K', 'P'],
  basketball: ['PG', 'SG', 'SF', 'PF', 'C'],
  baseball: ['SP', 'RP', 'C', '1B', '2B', '3B', 'SS', 'LF', 'CF', 'RF', 'DH'],
}

const WATCHLIST_STATUSES = [
  'Priority Target', 'Hot Lead', 'Warm', 'Cold', 'Offered', 'Committed', 'Monitoring', 'Passed'
]

export default function ProspectsPage() {
  const router = useRouter()
  const [orgConfig, setOrgConfig] = useState<OrgConfig | null>(null)
  const [prospects, setProspects] = useState<Prospect[]>([])
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedPosition, setSelectedPosition] = useState<string | null>(null)
  const [selectedStatus, setSelectedStatus] = useState<string | null>(null)
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid')
  const [scraping, setScraping] = useState(false)
  const [scrapeName, setScrapeName] = useState('')
  const [showScrapeForm, setShowScrapeForm] = useState(false)
  const [analyzingId, setAnalyzingId] = useState<string | null>(null)

  useEffect(() => {
    try {
      const stored = localStorage.getItem('scouthq_org_config')
      if (stored) setOrgConfig(JSON.parse(stored))
      const storedProspects = localStorage.getItem('scouthq_prospects')
      if (storedProspects) setProspects(JSON.parse(storedProspects))
    } catch {}
  }, [])

  const saveProspects = useCallback((updated: Prospect[]) => {
    setProspects(updated)
    localStorage.setItem('scouthq_prospects', JSON.stringify(updated))
  }, [])

  const handleScrape = async () => {
    if (!orgConfig || !scrapeName.trim()) return
    setScraping(true)
    try {
      const res = await fetch('/api/scrape', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: scrapeName.trim(),
          sport: orgConfig.sport,
          orgType: orgConfig.orgType,
          league: orgConfig.league,
        }),
      })
      if (!res.ok) throw new Error(`Scrape failed: ${res.status}`)
      const data = await res.json()
      const newProspect = data as Prospect
      const updated = [newProspect, ...prospects]
      saveProspects(updated)
      setScrapeName('')
      setShowScrapeForm(false)
      toast.success(`${newProspect.name} added to prospects`)
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Scrape failed')
    } finally {
      setScraping(false)
    }
  }

  const handleAnalyze = async (prospect: Prospect) => {
    if (!orgConfig) return
    setAnalyzingId(prospect.id)
    try {
      const res = await fetch('/api/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prospect,
          orgConfig,
          rosterGaps: [],
          budgetConfig: orgConfig.budgetConfig,
        }),
      })
      if (!res.ok) throw new Error('Analysis failed')
      const fit = (await res.json()) as FitAnalysis
      // Store analysis and navigate to detail
      sessionStorage.setItem(`fit_${prospect.id}`, JSON.stringify(fit))
      router.push(`/prospects/${prospect.id}`)
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Analysis failed')
    } finally {
      setAnalyzingId(null)
    }
  }

  const positions = orgConfig ? (POSITIONS[orgConfig.sport] ?? []) : []

  const filtered = prospects.filter(p => {
    const matchesSearch = !searchQuery || p.name.toLowerCase().includes(searchQuery.toLowerCase())
      || (p.school ?? p.team ?? '').toLowerCase().includes(searchQuery.toLowerCase())
    const matchesPosition = !selectedPosition || p.position === selectedPosition
    const matchesStatus = !selectedStatus || p.watchlistStatus === selectedStatus
    return matchesSearch && matchesPosition && matchesStatus
  })

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <h1 className="font-heading text-display-sm text-text-primary tracking-wide">PROSPECTS</h1>
        <Button size="sm" className="gap-2 self-start" onClick={() => setShowScrapeForm(v => !v)}>
          <Plus className="h-4 w-4" /> Add Prospect
        </Button>
      </div>

      {/* Scrape form */}
      <AnimatePresence>
        {showScrapeForm && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="bg-surface border border-border rounded-xl p-4 overflow-hidden"
          >
            <p className="text-sm text-text-secondary font-subheading mb-3">
              Enter a player name to scrape their data from available sources.
            </p>
            <div className="flex gap-2">
              <Input
                placeholder="e.g. Patrick Mahomes, Jaylen Brown, Shohei Ohtani"
                value={scrapeName}
                onChange={e => setScrapeName(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && handleScrape()}
                className="flex-1"
              />
              <Button onClick={handleScrape} isLoading={scraping} size="sm">
                {scraping ? 'Scraping...' : 'Scrape'}
              </Button>
              <Button variant="ghost" size="sm" onClick={() => setShowScrapeForm(false)}>
                <X className="h-4 w-4" />
              </Button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Search + filters */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-text-muted" />
          <input
            type="text"
            placeholder="Search prospects..."
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            className="flex h-9 w-full rounded border border-border bg-surface pl-9 pr-3 text-sm text-text-primary placeholder:text-text-muted focus:outline-none focus:ring-2 focus:ring-primary"
          />
          {searchQuery && (
            <button onClick={() => setSearchQuery('')} className="absolute right-3 top-1/2 -translate-y-1/2 text-text-muted hover:text-text-primary">
              <X className="h-4 w-4" />
            </button>
          )}
        </div>
        <div className="flex items-center gap-1 p-1 bg-surface border border-border rounded-lg">
          <button
            onClick={() => setViewMode('grid')}
            className={cn('p-1.5 rounded transition-colors', viewMode === 'grid' ? 'bg-primary/10 text-primary' : 'text-text-muted hover:text-text-primary')}
          >
            <LayoutGrid className="h-4 w-4" />
          </button>
          <button
            onClick={() => setViewMode('list')}
            className={cn('p-1.5 rounded transition-colors', viewMode === 'list' ? 'bg-primary/10 text-primary' : 'text-text-muted hover:text-text-primary')}
          >
            <List className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Position filters */}
      {positions.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          <button
            onClick={() => setSelectedPosition(null)}
            className={cn(
              'px-3 py-1 rounded-full text-xs font-subheading font-semibold border transition-all',
              !selectedPosition ? 'border-primary bg-primary/10 text-primary' : 'border-border text-text-muted hover:border-primary'
            )}
          >
            All
          </button>
          {positions.map(pos => (
            <button
              key={pos}
              onClick={() => setSelectedPosition(selectedPosition === pos ? null : pos)}
              className={cn(
                'px-3 py-1 rounded-full text-xs font-subheading font-semibold border transition-all',
                selectedPosition === pos
                  ? 'border-primary bg-primary/10 text-primary'
                  : 'border-border text-text-muted hover:border-primary'
              )}
            >
              {pos}
            </button>
          ))}
        </div>
      )}

      {/* Count */}
      <p className="text-text-muted text-xs font-subheading">
        {filtered.length} prospect{filtered.length !== 1 ? 's' : ''}
        {(selectedPosition || selectedStatus || searchQuery) && ' (filtered)'}
      </p>

      {/* Prospect grid/list */}
      {filtered.length === 0 ? (
        <div className="text-center py-16">
          <p className="text-text-muted text-sm">No prospects found.</p>
          <Button variant="outline" size="sm" className="mt-4" onClick={() => setShowScrapeForm(true)}>
            <Plus className="h-4 w-4 mr-1" /> Add your first prospect
          </Button>
        </div>
      ) : (
        <div className={cn(
          viewMode === 'grid'
            ? 'grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4'
            : 'space-y-2'
        )}>
          <AnimatePresence>
            {filtered.map(prospect => (
              <div key={prospect.id} className="relative">
                {analyzingId === prospect.id && (
                  <div className="absolute inset-0 bg-background/60 rounded-xl z-10 flex items-center justify-center">
                    <Loader2 className="h-6 w-6 text-primary animate-spin" />
                  </div>
                )}
                <ProspectCard
                  prospect={prospect}
                  orgConfig={orgConfig ?? undefined}
                  onAnalyze={handleAnalyze}
                  onViewDetail={(p) => router.push(`/prospects/${p.id}`)}
                  showStats
                />
              </div>
            ))}
          </AnimatePresence>
        </div>
      )}
    </div>
  )
}

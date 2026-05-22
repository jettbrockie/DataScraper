'use client'

import { useState, useEffect, useRef } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { motion } from 'framer-motion'
import type { Prospect, OrgConfig, FitAnalysis } from '@/lib/types'
import { cn, formatCurrency } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import {
  ArrowLeft, Zap, FileText, Phone, Star, AlertTriangle,
  TrendingUp, DollarSign, Target, Loader2, ChevronRight
} from 'lucide-react'
import toast from 'react-hot-toast'
import ReactMarkdown from 'react-markdown'

function ScoreBar({ score }: { score: number }) {
  const color = score >= 75 ? 'bg-success' : score >= 50 ? 'bg-accent' : 'bg-error'
  return (
    <div className="flex items-center gap-3">
      <div className="flex-1 h-2 bg-surface-elevated rounded-full overflow-hidden">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${score}%` }}
          transition={{ duration: 0.8, ease: 'easeOut' }}
          className={cn('h-full rounded-full', color)}
        />
      </div>
      <span className={cn('font-heading text-xl tabular-nums', color === 'bg-success' ? 'text-success' : color === 'bg-accent' ? 'text-accent' : 'text-error')}>
        {score}
      </span>
    </div>
  )
}

function StatRow({ label, value }: { label: string; value: string | number | null | undefined }) {
  if (value == null) return null
  return (
    <div className="flex justify-between items-center py-2 border-b border-border last:border-0">
      <span className="text-text-muted text-xs font-subheading uppercase tracking-wide">{label}</span>
      <span className="text-text-primary text-sm font-subheading font-semibold">{value}</span>
    </div>
  )
}

export default function ProspectDetailPage() {
  const params = useParams()
  const router = useRouter()
  const id = params?.id as string

  const [prospect, setProspect] = useState<Prospect | null>(null)
  const [orgConfig, setOrgConfig] = useState<OrgConfig | null>(null)
  const [fitAnalysis, setFitAnalysis] = useState<FitAnalysis | null>(null)
  const [analyzing, setAnalyzing] = useState(false)
  const [report, setReport] = useState('')
  const [reportStreaming, setReportStreaming] = useState(false)
  const [notes, setNotes] = useState('')
  const reportRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    try {
      const storedConfig = localStorage.getItem('scouthq_org_config')
      if (storedConfig) setOrgConfig(JSON.parse(storedConfig))

      const storedProspects = localStorage.getItem('scouthq_prospects')
      if (storedProspects) {
        const prospects: Prospect[] = JSON.parse(storedProspects)
        const found = prospects.find(p => p.id === id)
        if (found) setProspect(found)
      }

      const cachedFit = sessionStorage.getItem(`fit_${id}`)
      if (cachedFit) setFitAnalysis(JSON.parse(cachedFit))
    } catch {}
  }, [id])

  async function handleAnalyze() {
    if (!prospect || !orgConfig) return
    setAnalyzing(true)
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
      const fit = await res.json() as FitAnalysis
      setFitAnalysis(fit)
      sessionStorage.setItem(`fit_${id}`, JSON.stringify(fit))
      toast.success('AI analysis complete')
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Analysis failed')
    } finally {
      setAnalyzing(false)
    }
  }

  async function handleGenerateReport() {
    if (!prospect || !orgConfig) return
    setReportStreaming(true)
    setReport('')
    try {
      const res = await fetch('/api/report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prospect, notes, orgContext: orgConfig }),
      })
      if (!res.ok || !res.body) throw new Error('Report failed')

      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let acc = ''
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        acc += decoder.decode(value, { stream: true })
        setReport(acc)
        reportRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
      }
      toast.success('Report generated')
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Report failed')
    } finally {
      setReportStreaming(false)
    }
  }

  if (!prospect) {
    return (
      <div className="flex items-center justify-center h-64">
        <p className="text-text-muted">Prospect not found.</p>
      </div>
    )
  }

  const sport = orgConfig?.sport ?? prospect.sport
  const isPro = orgConfig?.orgType === 'pro' || prospect.orgType === 'pro'

  return (
    <div className="space-y-5">
      {/* Back button */}
      <Button variant="ghost" size="sm" className="gap-2 -ml-2" onClick={() => router.back()}>
        <ArrowLeft className="h-4 w-4" /> Back
      </Button>

      {/* Profile header */}
      <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-surface border border-border rounded-xl p-5"
      >
        <div className="flex flex-col sm:flex-row sm:items-start gap-4">
          <div className="h-16 w-16 rounded-full bg-surface-elevated border border-border flex items-center justify-center flex-shrink-0">
            {prospect.imageUrl ? (
              <img src={prospect.imageUrl} alt={prospect.name} className="h-16 w-16 rounded-full object-cover" />
            ) : (
              <span className="font-heading text-2xl text-primary">{prospect.name.charAt(0)}</span>
            )}
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex flex-wrap items-center gap-2 mb-1">
              <h1 className="font-heading text-display-sm text-text-primary tracking-wide">
                {prospect.name.toUpperCase()}
              </h1>
              {prospect.priority === 'high' && <Star className="h-5 w-5 text-accent fill-accent" />}
            </div>
            <p className="text-text-secondary text-sm font-subheading">
              {prospect.position}
              {(prospect.school ?? prospect.team) && ` · ${prospect.school ?? prospect.team}`}
              {prospect.age != null && ` · Age ${prospect.age}`}
            </p>
            <div className="flex flex-wrap gap-1.5 mt-2">
              {prospect.height && <Badge variant="outline">{prospect.height}</Badge>}
              {prospect.weight != null && <Badge variant="outline">{prospect.weight} lbs</Badge>}
              {prospect.watchlistStatus && (
                <Badge variant="secondary">{prospect.watchlistStatus}</Badge>
              )}
              {prospect.contractStatus && (
                <Badge variant="outline" className="capitalize">
                  {prospect.contractStatus.replace('_', ' ')}
                </Badge>
              )}
            </div>
          </div>
          <div className="flex gap-2 flex-shrink-0">
            <Button variant="secondary" size="sm" className="gap-1" onClick={handleAnalyze} isLoading={analyzing}>
              <Zap className="h-4 w-4" /> AI Fit
            </Button>
            <Button variant="outline" size="sm" className="gap-1" onClick={handleGenerateReport}>
              <FileText className="h-4 w-4" /> Report
            </Button>
          </div>
        </div>
      </motion.div>

      {/* Fit analysis */}
      {fitAnalysis && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="bg-surface border border-border rounded-xl p-5"
        >
          <h2 className="font-heading text-lg tracking-wide text-text-primary mb-4">AI FIT ANALYSIS</h2>
          <div className="mb-3">
            <p className="text-text-muted text-xs font-subheading uppercase tracking-wide mb-1">Fit Score</p>
            <ScoreBar score={fitAnalysis.fitScore} />
          </div>
          <p className="text-text-secondary text-sm mb-3">{fitAnalysis.fitReason}</p>
          <div className="grid sm:grid-cols-2 gap-3">
            {fitAnalysis.schemeCompatibility && (
              <div className="p-3 bg-surface-elevated rounded-lg border border-border">
                <p className="text-xs text-text-muted font-subheading mb-1">Scheme Fit</p>
                <p className="text-sm text-text-primary">{fitAnalysis.schemeCompatibility}</p>
              </div>
            )}
            {fitAnalysis.budgetFeasibility && (
              <div className="p-3 bg-surface-elevated rounded-lg border border-border">
                <p className="text-xs text-text-muted font-subheading mb-1">Budget</p>
                <p className="text-sm text-text-primary">{fitAnalysis.budgetFeasibility}</p>
              </div>
            )}
            {fitAnalysis.capImpact && (
              <div className="p-3 bg-surface-elevated rounded-lg border border-border">
                <p className="text-xs text-text-muted font-subheading mb-1">Cap Impact</p>
                <p className="text-sm text-text-primary">{fitAnalysis.capImpact}</p>
              </div>
            )}
            {fitAnalysis.nilConsiderations && (
              <div className="p-3 bg-surface-elevated rounded-lg border border-border">
                <p className="text-xs text-text-muted font-subheading mb-1">NIL</p>
                <p className="text-sm text-text-primary">{fitAnalysis.nilConsiderations}</p>
              </div>
            )}
          </div>
          {fitAnalysis.redFlags.length > 0 && (
            <div className="mt-3 p-3 bg-red-500/5 rounded-lg border border-red-500/20">
              <p className="text-xs text-red-400 font-subheading mb-1">Red Flags</p>
              {fitAnalysis.redFlags.map((f, i) => (
                <p key={i} className="text-sm text-red-400 flex items-start gap-1.5 mt-1">
                  <AlertTriangle className="h-3.5 w-3.5 mt-0.5 flex-shrink-0" /> {f}
                </p>
              ))}
            </div>
          )}
          <div className="mt-3 flex items-center gap-2">
            <span className="text-text-muted text-xs font-subheading">Recommendation:</span>
            <Badge variant={
              fitAnalysis.recommendation === 'Priority' ? 'default' :
              fitAnalysis.recommendation === 'Monitor' ? 'secondary' : 'outline'
            }>{fitAnalysis.recommendation}</Badge>
          </div>
        </motion.div>
      )}

      {/* Tabs */}
      <Tabs defaultValue="stats">
        <TabsList>
          <TabsTrigger value="stats">Stats</TabsTrigger>
          <TabsTrigger value="bio">Bio</TabsTrigger>
          {isPro && <TabsTrigger value="contract">Contract</TabsTrigger>}
          <TabsTrigger value="report">Scouting Report</TabsTrigger>
        </TabsList>

        <TabsContent value="stats" className="mt-4">
          <div className="bg-surface border border-border rounded-xl p-4">
            {sport === 'football' && prospect.nflStats && (
              <div className="space-y-0">
                <StatRow label="Passing Yards" value={prospect.nflStats.passingYards} />
                <StatRow label="Rushing Yards" value={prospect.nflStats.rushingYards} />
                <StatRow label="Receptions" value={prospect.nflStats.receptions} />
                <StatRow label="Tackles" value={prospect.nflStats.tackles} />
                <StatRow label="Sacks" value={prospect.nflStats.sacks} />
                <StatRow label="40-Yard Dash" value={prospect.nflStats.fortyYardDash ? `${prospect.nflStats.fortyYardDash}s` : null} />
                <StatRow label="Vertical Leap" value={prospect.nflStats.verticalLeap ? `${prospect.nflStats.verticalLeap}"` : null} />
              </div>
            )}
            {sport === 'basketball' && prospect.nbaStats && (
              <div className="space-y-0">
                <StatRow label="Points Per Game" value={prospect.nbaStats.points?.toFixed(1)} />
                <StatRow label="Rebounds Per Game" value={prospect.nbaStats.rebounds?.toFixed(1)} />
                <StatRow label="Assists Per Game" value={prospect.nbaStats.assists?.toFixed(1)} />
                <StatRow label="FG%" value={prospect.nbaStats.fgPct ? `${(prospect.nbaStats.fgPct * 100).toFixed(1)}%` : null} />
                <StatRow label="3P%" value={prospect.nbaStats.threePtPct ? `${(prospect.nbaStats.threePtPct * 100).toFixed(1)}%` : null} />
                <StatRow label="PER" value={prospect.nbaStats.per?.toFixed(1)} />
                <StatRow label="Win Shares" value={prospect.nbaStats.winShares?.toFixed(1)} />
                <StatRow label="BPM" value={prospect.nbaStats.bpm?.toFixed(1)} />
              </div>
            )}
            {sport === 'baseball' && prospect.mlbStats && (
              <div className="space-y-0">
                <StatRow label="Batting Average" value={prospect.mlbStats.avg?.toFixed(3)} />
                <StatRow label="OBP" value={prospect.mlbStats.obp?.toFixed(3)} />
                <StatRow label="Slugging" value={prospect.mlbStats.slg?.toFixed(3)} />
                <StatRow label="OPS" value={prospect.mlbStats.ops?.toFixed(3)} />
                <StatRow label="wRC+" value={prospect.mlbStats.wrcPlus} />
                <StatRow label="WAR" value={prospect.mlbStats.war?.toFixed(1)} />
                <StatRow label="ERA" value={prospect.mlbStats.era?.toFixed(2)} />
                <StatRow label="FIP" value={prospect.mlbStats.fip?.toFixed(2)} />
                <StatRow label="Exit Velocity" value={prospect.mlbStats.exitVelocity ? `${prospect.mlbStats.exitVelocity} mph` : null} />
                <StatRow label="Barrel Rate" value={prospect.mlbStats.barrelRate ? `${prospect.mlbStats.barrelRate?.toFixed(1)}%` : null} />
              </div>
            )}
            {!prospect.nflStats && !prospect.nbaStats && !prospect.mlbStats && (
              <p className="text-text-muted text-sm text-center py-8">No stats available. Scrape this player to add stats.</p>
            )}
          </div>
        </TabsContent>

        <TabsContent value="bio" className="mt-4">
          <div className="bg-surface border border-border rounded-xl p-4 space-y-0">
            <StatRow label="Age" value={prospect.age} />
            <StatRow label="Height" value={prospect.height} />
            <StatRow label="Weight" value={prospect.weight ? `${prospect.weight} lbs` : null} />
            <StatRow label="Hometown" value={prospect.hometown} />
            <StatRow label="Position" value={prospect.position} />
            <StatRow label="School / Team" value={prospect.school ?? prospect.team} />
            <StatRow label="Eligibility Remaining" value={prospect.eligibilityRemaining != null ? `${prospect.eligibilityRemaining} year(s)` : null} />
            <StatRow label="Transfer Portal" value={prospect.transferPortalStatus} />
            <StatRow label="Minor League Level" value={prospect.minorLeagueLevel} />
            <StatRow label="Agent" value={prospect.agentName} />
            <StatRow label="Draft Year" value={prospect.draftYear} />
            {prospect.draftRound != null && (
              <StatRow label="Draft" value={`Rd ${prospect.draftRound}, Pick ${prospect.draftPick ?? '?'}`} />
            )}
          </div>
        </TabsContent>

        {isPro && (
          <TabsContent value="contract" className="mt-4">
            <div className="bg-surface border border-border rounded-xl p-4 space-y-0">
              <StatRow label="Status" value={prospect.contractStatus?.replace('_', ' ')} />
              <StatRow label="Total Value" value={prospect.contractValue ? formatCurrency(prospect.contractValue) : null} />
              <StatRow label="AAV" value={prospect.aav ? formatCurrency(prospect.aav) : null} />
              <StatRow label="Cap Hit" value={prospect.capHit ? formatCurrency(prospect.capHit) : null} />
              <StatRow label="Years Remaining" value={prospect.contractYears} />
              <StatRow label="Service Time" value={prospect.serviceTime ? `${prospect.serviceTime} years` : null} />
              <StatRow label="Options Remaining" value={prospect.optionsRemaining} />
              <StatRow label="Agent" value={prospect.agentName} />
            </div>
          </TabsContent>
        )}

        <TabsContent value="report" className="mt-4">
          <div className="bg-surface border border-border rounded-xl p-5">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-heading text-base text-text-primary tracking-wide">SCOUTING REPORT</h3>
              <Button
                size="sm"
                variant="secondary"
                onClick={handleGenerateReport}
                isLoading={reportStreaming}
                className="gap-2"
              >
                <FileText className="h-4 w-4" />
                {report ? 'Regenerate' : 'Generate Report'}
              </Button>
            </div>
            {!report && !reportStreaming && (
              <div>
                <p className="text-text-muted text-sm mb-3">Add scout notes (optional):</p>
                <textarea
                  value={notes}
                  onChange={e => setNotes(e.target.value)}
                  placeholder="Additional observations, interview notes, workout impressions..."
                  className="w-full h-24 bg-surface-elevated border border-border rounded-lg p-3 text-sm text-text-primary placeholder:text-text-muted focus:outline-none focus:ring-2 focus:ring-primary resize-none"
                />
              </div>
            )}
            {reportStreaming && !report && (
              <div className="flex items-center gap-2 py-8 justify-center">
                <Loader2 className="h-5 w-5 text-primary animate-spin" />
                <p className="text-text-muted text-sm">Generating report...</p>
              </div>
            )}
            {report && (
              <div ref={reportRef} className="prose prose-invert prose-sm max-w-none">
                <ReactMarkdown>{report}</ReactMarkdown>
              </div>
            )}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  )
}

'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { motion } from 'framer-motion'
import type { Prospect, OrgConfig, PipelineEntry } from '@/lib/types'
import { ProspectCard } from '@/components/prospects/ProspectCard'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import { Users, Plus, ChevronRight } from 'lucide-react'

const PIPELINE_STAGES = [
  'identified', 'contacted', 'evaluating', 'offer_extended', 'committed', 'signed', 'passed'
]

const STAGE_COLORS: Record<string, string> = {
  identified: 'border-border',
  contacted: 'border-blue-500/40',
  evaluating: 'border-yellow-500/40',
  offer_extended: 'border-orange-500/40',
  committed: 'border-green-500/40',
  signed: 'border-success',
  passed: 'border-red-500/30 opacity-60',
}

export default function RosterPage() {
  const router = useRouter()
  const [orgConfig, setOrgConfig] = useState<OrgConfig | null>(null)
  const [prospects, setProspects] = useState<Prospect[]>([])
  const [pipeline, setPipeline] = useState<PipelineEntry[]>([])
  const [activeTab, setActiveTab] = useState<'kanban' | 'list'>('kanban')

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

  function addToPipeline(prospect: Prospect) {
    if (pipeline.find(e => e.prospect.id === prospect.id)) return
    const entry: PipelineEntry = {
      id: `pe_${Date.now()}`,
      prospect,
      stage: 'identified',
      updatedAt: new Date().toISOString(),
    }
    const updated = [...pipeline, entry]
    setPipeline(updated)
    localStorage.setItem('scouthq_pipeline', JSON.stringify(updated))
  }

  function moveStage(entryId: string, stage: string) {
    const updated = pipeline.map(e => e.id === entryId ? { ...e, stage, updatedAt: new Date().toISOString() } : e)
    setPipeline(updated)
    localStorage.setItem('scouthq_pipeline', JSON.stringify(updated))
  }

  const byStage = (stage: string) => pipeline.filter(e => e.stage === stage)

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <h1 className="font-heading text-display-sm text-text-primary tracking-wide">PIPELINE</h1>
        <Button size="sm" className="gap-2 self-start" onClick={() => router.push('/prospects')}>
          <Plus className="h-4 w-4" /> Add to Pipeline
        </Button>
      </div>

      {/* Tab toggle */}
      <div className="flex gap-1 p-1 bg-surface border border-border rounded-lg w-fit">
        {(['kanban', 'list'] as const).map(tab => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={cn(
              'px-4 py-1.5 rounded text-xs font-subheading font-semibold uppercase tracking-wide transition-all',
              activeTab === tab ? 'bg-primary/10 text-primary' : 'text-text-muted hover:text-text-primary'
            )}
          >
            {tab}
          </button>
        ))}
      </div>

      {activeTab === 'kanban' && (
        <div className="overflow-x-auto pb-4">
          <div className="flex gap-4 min-w-max">
            {PIPELINE_STAGES.map(stage => {
              const entries = byStage(stage)
              return (
                <div key={stage} className="w-60 flex-shrink-0">
                  <div className="flex items-center justify-between mb-2">
                    <h3 className="text-xs font-subheading font-semibold uppercase tracking-wide text-text-muted">
                      {stage.replace('_', ' ')}
                    </h3>
                    <Badge variant="outline" className="text-xs">{entries.length}</Badge>
                  </div>
                  <div className={cn('min-h-32 rounded-lg border-2 p-2 space-y-2', STAGE_COLORS[stage])}>
                    {entries.map(entry => (
                      <div
                        key={entry.id}
                        className="bg-surface rounded-lg p-3 border border-border cursor-pointer hover:border-primary/40 transition-all"
                        onClick={() => router.push(`/prospects/${entry.prospect.id}`)}
                      >
                        <p className="text-text-primary text-xs font-subheading font-semibold truncate">
                          {entry.prospect.name}
                        </p>
                        <p className="text-text-muted text-xs">{entry.prospect.position}</p>
                        {stage !== 'signed' && stage !== 'passed' && (
                          <select
                            value={entry.stage}
                            onChange={e => { e.stopPropagation(); moveStage(entry.id, e.target.value) }}
                            onClick={e => e.stopPropagation()}
                            className="mt-2 w-full text-xs bg-surface-elevated border border-border rounded px-1.5 py-0.5 text-text-secondary focus:outline-none"
                          >
                            {PIPELINE_STAGES.map(s => (
                              <option key={s} value={s}>{s.replace('_', ' ')}</option>
                            ))}
                          </select>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {activeTab === 'list' && (
        <div className="space-y-2">
          {pipeline.length === 0 ? (
            <div className="text-center py-16">
              <Users className="h-8 w-8 text-text-muted mx-auto mb-2" />
              <p className="text-text-muted text-sm">No prospects in pipeline yet.</p>
              <Button variant="outline" size="sm" className="mt-4" onClick={() => router.push('/prospects')}>
                <Plus className="h-4 w-4 mr-1" /> Add Prospects
              </Button>
            </div>
          ) : (
            pipeline.map(entry => (
              <motion.div
                key={entry.id}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="flex items-center gap-3 p-3 bg-surface border border-border rounded-lg hover:border-primary/40 transition-all cursor-pointer"
                onClick={() => router.push(`/prospects/${entry.prospect.id}`)}
              >
                <div className="flex-1 min-w-0">
                  <p className="text-text-primary font-subheading font-semibold text-sm truncate">
                    {entry.prospect.name}
                  </p>
                  <p className="text-text-muted text-xs">{entry.prospect.position} · {entry.prospect.school ?? entry.prospect.team ?? '—'}</p>
                </div>
                <Badge variant="outline" className="capitalize text-xs flex-shrink-0">
                  {entry.stage.replace('_', ' ')}
                </Badge>
                <ChevronRight className="h-4 w-4 text-text-muted" />
              </motion.div>
            ))
          )}
        </div>
      )}

      {/* Prospects not yet in pipeline */}
      {prospects.filter(p => !pipeline.find(e => e.prospect.id === p.id)).length > 0 && (
        <div className="mt-8">
          <h2 className="font-heading text-base text-text-primary tracking-wide mb-3">ADD TO PIPELINE</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {prospects
              .filter(p => !pipeline.find(e => e.prospect.id === p.id))
              .map(p => (
                <div key={p.id} className="flex items-center gap-2 p-3 bg-surface border border-border rounded-lg">
                  <div className="flex-1 min-w-0">
                    <p className="text-text-primary text-sm font-subheading font-semibold truncate">{p.name}</p>
                    <p className="text-text-muted text-xs">{p.position}</p>
                  </div>
                  <Button variant="secondary" size="sm" onClick={() => addToPipeline(p)}>
                    Add
                  </Button>
                </div>
              ))}
          </div>
        </div>
      )}
    </div>
  )
}

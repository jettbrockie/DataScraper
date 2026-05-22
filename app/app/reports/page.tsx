'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { motion } from 'framer-motion'
import type { Prospect, OrgConfig } from '@/lib/types'
import { Button } from '@/components/ui/button'
import { FileText, Loader2, ChevronRight, Download } from 'lucide-react'
import toast from 'react-hot-toast'
import ReactMarkdown from 'react-markdown'

export default function ReportsPage() {
  const router = useRouter()
  const [orgConfig, setOrgConfig] = useState<OrgConfig | null>(null)
  const [prospects, setProspects] = useState<Prospect[]>([])
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [notes, setNotes] = useState('')
  const [report, setReport] = useState('')
  const [streaming, setStreaming] = useState(false)

  useEffect(() => {
    try {
      const stored = localStorage.getItem('scouthq_org_config')
      if (stored) setOrgConfig(JSON.parse(stored))
      const storedProspects = localStorage.getItem('scouthq_prospects')
      if (storedProspects) setProspects(JSON.parse(storedProspects))
    } catch {}
  }, [])

  const selectedProspect = prospects.find(p => p.id === selectedId) ?? null

  async function handleGenerate() {
    if (!selectedProspect || !orgConfig) return
    setStreaming(true)
    setReport('')
    try {
      const res = await fetch('/api/report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prospect: selectedProspect, notes, orgContext: orgConfig }),
      })
      if (!res.ok || !res.body) throw new Error('Generation failed')
      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let acc = ''
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        acc += decoder.decode(value, { stream: true })
        setReport(acc)
      }
      toast.success('Report generated')
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Generation failed')
    } finally {
      setStreaming(false)
    }
  }

  function handleDownload() {
    if (!report) return
    const blob = new Blob([report], { type: 'text/markdown' })
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `${selectedProspect?.name ?? 'report'}_scouting_report.md`
    a.click()
  }

  return (
    <div className="space-y-5">
      <h1 className="font-heading text-display-sm text-text-primary tracking-wide">REPORTS</h1>

      <div className="grid lg:grid-cols-3 gap-5">
        {/* Sidebar: prospect selector */}
        <div className="bg-surface border border-border rounded-xl p-4 space-y-2">
          <h2 className="font-heading text-sm text-text-primary tracking-wide mb-3">SELECT PROSPECT</h2>
          {prospects.length === 0 ? (
            <p className="text-text-muted text-sm">No prospects yet.{' '}
              <button className="text-primary hover:underline" onClick={() => router.push('/prospects')}>Add some</button>
            </p>
          ) : (
            prospects.map(p => (
              <button
                key={p.id}
                onClick={() => { setSelectedId(p.id); setReport('') }}
                className={`w-full flex items-center gap-2 p-2.5 rounded-lg border text-left transition-all ${
                  selectedId === p.id ? 'border-primary bg-primary/5' : 'border-border hover:border-primary/40'
                }`}
              >
                <div className="flex-1 min-w-0">
                  <p className="text-text-primary text-xs font-subheading font-semibold truncate">{p.name}</p>
                  <p className="text-text-muted text-xs">{p.position}</p>
                </div>
                <ChevronRight className="h-3 w-3 text-text-muted flex-shrink-0" />
              </button>
            ))
          )}
        </div>

        {/* Main: report area */}
        <div className="lg:col-span-2 space-y-4">
          {selectedProspect ? (
            <>
              <div className="bg-surface border border-border rounded-xl p-4">
                <h3 className="font-subheading font-semibold text-text-primary mb-3">
                  {selectedProspect.name} — {selectedProspect.position}
                </h3>
                <p className="text-text-muted text-xs mb-2">Scout notes (optional):</p>
                <textarea
                  value={notes}
                  onChange={e => setNotes(e.target.value)}
                  placeholder="Add your observations before generating..."
                  className="w-full h-20 bg-surface-elevated border border-border rounded-lg p-3 text-sm text-text-primary placeholder:text-text-muted focus:outline-none focus:ring-2 focus:ring-primary resize-none"
                />
                <div className="flex gap-2 mt-3">
                  <Button onClick={handleGenerate} isLoading={streaming} className="gap-2">
                    <FileText className="h-4 w-4" />
                    {report ? 'Regenerate' : 'Generate Report'}
                  </Button>
                  {report && (
                    <Button variant="secondary" size="sm" onClick={handleDownload} className="gap-2">
                      <Download className="h-4 w-4" /> Download .md
                    </Button>
                  )}
                </div>
              </div>

              {streaming && !report && (
                <div className="flex items-center gap-2 py-6 justify-center text-text-muted">
                  <Loader2 className="h-5 w-5 animate-spin text-primary" />
                  <span className="text-sm">Generating AI scouting report...</span>
                </div>
              )}

              {report && (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="bg-surface border border-border rounded-xl p-5 prose prose-invert prose-sm max-w-none"
                >
                  <ReactMarkdown>{report}</ReactMarkdown>
                </motion.div>
              )}
            </>
          ) : (
            <div className="flex items-center justify-center h-48 bg-surface border border-border rounded-xl">
              <p className="text-text-muted text-sm">Select a prospect to generate a report.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

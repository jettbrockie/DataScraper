'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import type { Prospect, OrgConfig } from '@/lib/types'
import { Button } from '@/components/ui/button'
import { ArrowLeft, GitCompare } from 'lucide-react'

export default function ComparePage() {
  const router = useRouter()
  const [prospects, setProspects] = useState<Prospect[]>([])
  const [selected, setSelected] = useState<string[]>([])

  useEffect(() => {
    try {
      const stored = localStorage.getItem('scouthq_prospects')
      if (stored) setProspects(JSON.parse(stored))
    } catch {}
  }, [])

  const selectedProspects = prospects.filter(p => selected.includes(p.id))

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="sm" className="gap-2 -ml-2" onClick={() => router.back()}>
          <ArrowLeft className="h-4 w-4" /> Back
        </Button>
        <h1 className="font-heading text-display-sm text-text-primary tracking-wide flex items-center gap-2">
          <GitCompare className="h-6 w-6" /> COMPARE
        </h1>
      </div>

      <p className="text-text-muted text-sm">
        Select up to 3 prospects to compare side-by-side.
      </p>

      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {prospects.map(p => (
          <button
            key={p.id}
            onClick={() => {
              setSelected(prev =>
                prev.includes(p.id)
                  ? prev.filter(id => id !== p.id)
                  : prev.length < 3 ? [...prev, p.id] : prev
              )
            }}
            className={`p-3 rounded-lg border text-left transition-all ${
              selected.includes(p.id)
                ? 'border-primary bg-primary/5'
                : 'border-border hover:border-primary/40 bg-surface'
            }`}
          >
            <p className="text-text-primary text-sm font-subheading font-semibold">{p.name}</p>
            <p className="text-text-muted text-xs">{p.position} · {p.school ?? p.team ?? '—'}</p>
          </button>
        ))}
      </div>

      {selectedProspects.length >= 2 && (
        <div className="overflow-x-auto">
          <table className="w-full text-sm border-collapse">
            <thead>
              <tr className="border-b border-border">
                <th className="text-left py-2 px-3 text-text-muted font-subheading text-xs uppercase tracking-wide">Attribute</th>
                {selectedProspects.map(p => (
                  <th key={p.id} className="text-left py-2 px-3 text-text-primary font-subheading font-semibold">{p.name}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {[
                ['Position', (p: Prospect) => p.position],
                ['Age', (p: Prospect) => p.age],
                ['Height', (p: Prospect) => p.height],
                ['Weight', (p: Prospect) => p.weight ? `${p.weight} lbs` : '—'],
                ['School/Team', (p: Prospect) => p.school ?? p.team ?? '—'],
                ['Eligibility', (p: Prospect) => p.eligibilityRemaining != null ? `${p.eligibilityRemaining}yr` : '—'],
                ['Contract', (p: Prospect) => p.contractStatus ?? '—'],
              ].map(([label, fn]) => (
                <tr key={label as string} className="border-b border-border">
                  <td className="py-2 px-3 text-text-muted text-xs font-subheading">{label as string}</td>
                  {selectedProspects.map(p => (
                    <td key={p.id} className="py-2 px-3 text-text-primary">
                      {String((fn as (p: Prospect) => unknown)(p) ?? '—')}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

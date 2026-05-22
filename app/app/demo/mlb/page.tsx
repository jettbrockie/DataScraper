'use client'

import { motion } from 'framer-motion'
import { ProspectCard } from '@/components/prospects/ProspectCard'
import type { Prospect, OrgConfig } from '@/lib/types'
import { formatCurrency } from '@/lib/utils'

const ORG: OrgConfig = {
  id: 'demo-lad',
  name: 'Los Angeles Dodgers',
  sport: 'baseball',
  orgType: 'pro',
  league: 'MLB',
  playstyleConfig: { analyticsApproach: 'Heavy Analytics', bullpenPhilosophy: 'High Leverage First' },
  budgetConfig: { cbtThreshold: 237_000_000, currentPayroll: 224_000_000, draftSlotBudget: 8_500_000 },
}

const PROSPECTS: Prospect[] = [
  {
    id: 'p1', name: 'Dylan Cease', sport: 'baseball', orgType: 'pro', position: 'SP',
    age: 29, currentTeam: 'San Diego Padres', contractStatus: 'expiring', aav: 15_000_000,
    capHit: 15_000_000, height: "6'2\"", weight: 194, watchlistStatus: 'Priority Target',
    mlbStats: { era: 3.47, fip: 3.21, whip: 1.14, strikeoutsPer9: 10.9, war: 4.2 },
  },
  {
    id: 'p2', name: 'Jackson Merrill', sport: 'baseball', orgType: 'pro', position: 'CF',
    age: 22, currentTeam: 'San Diego Padres', contractStatus: 'active', aav: 770_000,
    capHit: 770_000, height: "6'3\"", weight: 195, watchlistStatus: 'Hot Lead',
    serviceTime: 1.0, optionsRemaining: 3,
    mlbStats: { avg: 0.292, ops: 0.806, homeRuns: 21, rbi: 82, exitVelocity: 91.2, barrelRate: 8.6, war: 4.1 },
  },
  {
    id: 'p3', name: 'Luis Robert Jr.', sport: 'baseball', orgType: 'pro', position: 'CF',
    age: 27, currentTeam: 'Chicago White Sox', contractStatus: 'active', aav: 15_000_000,
    capHit: 15_000_000, height: "6'3\"", weight: 230, watchlistStatus: 'Warm',
    mlbStats: { avg: 0.245, ops: 0.801, homeRuns: 24, stolenBases: 14, exitVelocity: 93.7, barrelRate: 12.1, war: 2.8 },
  },
  {
    id: 'p4', name: 'Gavin Stone', sport: 'baseball', orgType: 'pro', position: 'SP',
    age: 25, currentTeam: 'Los Angeles Dodgers', contractStatus: 'active', aav: 720_000,
    capHit: 720_000, height: "6'1\"", weight: 175, watchlistStatus: 'Monitoring',
    serviceTime: 1.1, optionsRemaining: 2,
    mlbStats: { era: 3.52, fip: 3.44, strikeoutsPer9: 9.4, whip: 1.18, war: 2.9 },
  },
  {
    id: 'p5', name: 'Pete Crow-Armstrong', sport: 'baseball', orgType: 'pro', position: 'CF',
    age: 22, currentTeam: 'Chicago Cubs', contractStatus: 'active', aav: 730_000,
    capHit: 730_000, height: "6'0\"", weight: 183, watchlistStatus: 'Warm',
    serviceTime: 0.9, optionsRemaining: 3,
    mlbStats: { avg: 0.276, ops: 0.778, homeRuns: 13, stolenBases: 27, war: 3.2 },
  },
  {
    id: 'p6', name: 'Roki Sasaki', sport: 'baseball', orgType: 'pro', position: 'SP',
    age: 23, currentTeam: 'Los Angeles Dodgers', contractStatus: 'active', aav: 3_000_000,
    capHit: 3_000_000, height: "6'3\"", weight: 210, watchlistStatus: 'Monitoring',
    mlbStats: { era: 4.02, fip: 3.78, strikeoutsPer9: 11.2, spinRate: 2680, war: 2.1 },
  },
]

export default function MLBDemoPage() {
  const cbtRemaining = (ORG.budgetConfig.cbtThreshold ?? 0) - (ORG.budgetConfig.currentPayroll ?? 0)

  return (
    <div className="space-y-6 p-4 lg:p-6 max-w-7xl mx-auto">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }}>
        <div className="flex items-center gap-3 mb-1">
          <span className="text-3xl">⚾</span>
          <h1 className="font-heading text-display-md text-text-primary tracking-wide">
            LOS ANGELES DODGERS
          </h1>
        </div>
        <p className="text-text-secondary text-sm font-subheading">
          MLB · Free Agent & Trade Targets Demo
        </p>
        <div className="flex flex-wrap gap-3 mt-3">
          <div className="px-3 py-1.5 bg-surface border border-border rounded-lg text-xs font-subheading text-text-secondary">
            CBT Threshold: <span className="text-text-primary font-semibold">{formatCurrency(ORG.budgetConfig.cbtThreshold ?? 0)}</span>
          </div>
          <div className="px-3 py-1.5 bg-surface border border-border rounded-lg text-xs font-subheading text-text-secondary">
            Current Payroll: <span className="text-text-primary font-semibold">{formatCurrency(ORG.budgetConfig.currentPayroll ?? 0)}</span>
          </div>
          <div className="px-3 py-1.5 bg-surface border border-border rounded-lg text-xs font-subheading text-text-secondary">
            CBT Space: <span className={cbtRemaining > 0 ? 'text-success font-semibold' : 'text-error font-semibold'}>
              {formatCurrency(Math.abs(cbtRemaining))}{cbtRemaining < 0 ? ' over' : ''}
            </span>
          </div>
        </div>
      </motion.div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {PROSPECTS.map((p, i) => (
          <motion.div
            key={p.id}
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0, transition: { delay: i * 0.07 } }}
          >
            <ProspectCard prospect={p} orgConfig={ORG} showStats />
          </motion.div>
        ))}
      </div>
    </div>
  )
}

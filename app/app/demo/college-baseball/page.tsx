'use client'

import { motion } from 'framer-motion'
import { ProspectCard } from '@/components/prospects/ProspectCard'
import type { Prospect, OrgConfig } from '@/lib/types'

const ORG: OrgConfig = {
  id: 'demo-vandy',
  name: 'Vanderbilt Commodores',
  sport: 'baseball',
  orgType: 'college',
  division: 'D1',
  conference: 'SEC',
  playstyleConfig: { analyticsApproach: 'Heavy Analytics', bullpenPhilosophy: 'Opener-Friendly' },
  budgetConfig: { totalScholarships: 11.7, availableScholarships: 3, nilBudget: 250_000, draftSlotBudget: 0 },
}

const PROSPECTS: Prospect[] = [
  {
    id: 'p1', name: 'Bryce Eldridge', sport: 'baseball', orgType: 'college', position: '1B',
    age: 19, school: 'Stanford', eligibilityRemaining: 3,
    height: "6'7\"", weight: 230, watchlistStatus: 'Priority Target', priority: 'high',
    collegeBaseballStats: {
      avg: 0.340, homeRuns: 17, rbi: 58, ops: 1.041, pgRanking: 3,
      draftProjection: 'Top 10 Pick',
    },
  },
  {
    id: 'p2', name: 'Chase Burns', sport: 'baseball', orgType: 'college', position: 'SP',
    age: 22, school: 'Wake Forest', eligibilityRemaining: 0,
    height: "6'3\"", weight: 215, watchlistStatus: 'Hot Lead',
    collegeBaseballStats: {
      era: 1.95, whip: 0.88, strikeouts: 122, pitchVelocity: 97,
      pgRanking: 5, draftProjection: 'Top 5 Pick',
    },
  },
  {
    id: 'p3', name: 'Travis Bazzana', sport: 'baseball', orgType: 'college', position: '2B',
    age: 21, school: 'Oregon State', eligibilityRemaining: 1,
    height: "5'10\"", weight: 185, watchlistStatus: 'Warm',
    collegeBaseballStats: {
      avg: 0.382, homeRuns: 22, stolenBases: 17, ops: 1.181,
      pgRanking: 8, draftProjection: 'First Round',
    },
  },
  {
    id: 'p4', name: 'Jac Caglianone', sport: 'baseball', orgType: 'college', position: 'SP/1B',
    age: 21, school: 'Florida', eligibilityRemaining: 1,
    height: "6'5\"", weight: 240, watchlistStatus: 'Monitoring',
    collegeBaseballStats: {
      era: 2.88, homeRuns: 31, avg: 0.321, pitchVelocity: 96,
      draftProjection: 'Top 10 Pick',
    },
  },
  {
    id: 'p5', name: 'Kevin McGonigle', sport: 'baseball', orgType: 'college', position: 'SS',
    age: 19, school: 'Recruiting (2025)', eligibilityRemaining: 4,
    height: "6'1\"", weight: 185, watchlistStatus: 'Offered',
    collegeBaseballStats: { pgRanking: 12, draftProjection: 'Second Round' },
  },
  {
    id: 'p6', name: 'Hurston Waldrep', sport: 'baseball', orgType: 'college', position: 'SP',
    age: 22, school: 'Florida (Transfer)', eligibilityRemaining: 1,
    transferPortalStatus: 'entered', height: "6'2\"", weight: 195,
    watchlistStatus: 'Warm',
    collegeBaseballStats: {
      era: 3.14, whip: 1.02, strikeouts: 108, pitchVelocity: 95,
    },
  },
]

export default function CollegeBaseballDemoPage() {
  return (
    <div className="space-y-6 p-4 lg:p-6 max-w-7xl mx-auto">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }}>
        <div className="flex items-center gap-3 mb-1">
          <span className="text-3xl">⚾</span>
          <h1 className="font-heading text-display-md text-text-primary tracking-wide">
            VANDERBILT COMMODORES
          </h1>
        </div>
        <p className="text-text-secondary text-sm font-subheading">
          College Baseball · Transfer Portal & Recruiting Demo
        </p>
        <div className="flex flex-wrap gap-3 mt-3">
          <div className="px-3 py-1.5 bg-surface border border-border rounded-lg text-xs font-subheading text-text-secondary">
            Scholarships Open: <span className="text-success font-semibold">3 equiv.</span>
          </div>
          <div className="px-3 py-1.5 bg-surface border border-border rounded-lg text-xs font-subheading text-text-secondary">
            NIL Budget: <span className="text-text-primary font-semibold">$250K</span>
          </div>
          <div className="px-3 py-1.5 bg-surface border border-border rounded-lg text-xs font-subheading text-text-secondary">
            Conference: <span className="text-text-primary font-semibold">SEC</span>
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

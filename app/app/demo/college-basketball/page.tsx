'use client'

import { motion } from 'framer-motion'
import { ProspectCard } from '@/components/prospects/ProspectCard'
import type { Prospect, OrgConfig } from '@/lib/types'

const ORG: OrgConfig = {
  id: 'demo-duke',
  name: 'Duke Blue Devils',
  sport: 'basketball',
  orgType: 'college',
  division: 'D1',
  conference: 'ACC',
  playstyleConfig: { offensiveScheme: 'Motion', defensiveScheme: 'Man-to-Man' },
  budgetConfig: { totalScholarships: 13, availableScholarships: 3, nilBudget: 800_000 },
}

const PROSPECTS: Prospect[] = [
  {
    id: 'p1', name: 'Boogie Fland', sport: 'basketball', orgType: 'college', position: 'PG',
    age: 18, school: 'Recruiting (2025)', eligibilityRemaining: 4,
    height: "6'3\"", weight: 175, watchlistStatus: 'Priority Target', priority: 'high',
  },
  {
    id: 'p2', name: 'Tahaad Pettiford', sport: 'basketball', orgType: 'college', position: 'PG',
    age: 19, school: 'Auburn (Transfer)', eligibilityRemaining: 3,
    transferPortalStatus: 'entered', height: "6'0\"", weight: 168,
    watchlistStatus: 'Hot Lead',
    nbaStats: { points: 14.2, assists: 4.4, rebounds: 2.8 },
  },
  {
    id: 'p3', name: 'Asa Newell', sport: 'basketball', orgType: 'college', position: 'PF',
    age: 18, school: 'Georgia', eligibilityRemaining: 3,
    height: "6'9\"", weight: 220, watchlistStatus: 'Warm',
    nbaStats: { points: 12.3, rebounds: 7.4, blocks: 1.8 },
  },
  {
    id: 'p4', name: 'Tre Johnson', sport: 'basketball', orgType: 'college', position: 'SG',
    age: 18, school: 'Texas', eligibilityRemaining: 3,
    height: "6'6\"", weight: 195, watchlistStatus: 'Monitoring',
    nbaStats: { points: 19.9, assists: 2.7, rebounds: 4.2 },
  },
  {
    id: 'p5', name: 'Jeremiah Fears', sport: 'basketball', orgType: 'college', position: 'PG',
    age: 18, school: 'Oklahoma', eligibilityRemaining: 3,
    height: "6'3\"", weight: 170, watchlistStatus: 'Warm',
    nbaStats: { points: 17.1, assists: 5.9, rebounds: 3.1 },
  },
  {
    id: 'p6', name: 'Noa Essengue', sport: 'basketball', orgType: 'college', position: 'SF',
    age: 18, school: 'Recruiting (International)', eligibilityRemaining: 4,
    height: "6'8\"", weight: 200, watchlistStatus: 'Monitoring',
  },
]

export default function CollegeBasketballDemoPage() {
  return (
    <div className="space-y-6 p-4 lg:p-6 max-w-7xl mx-auto">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }}>
        <div className="flex items-center gap-3 mb-1">
          <span className="text-3xl">🏀</span>
          <h1 className="font-heading text-display-md text-text-primary tracking-wide">
            DUKE BLUE DEVILS
          </h1>
        </div>
        <p className="text-text-secondary text-sm font-subheading">
          College Basketball · Transfer Portal & Recruiting Demo
        </p>
        <div className="flex flex-wrap gap-3 mt-3">
          <div className="px-3 py-1.5 bg-surface border border-border rounded-lg text-xs font-subheading text-text-secondary">
            Scholarships Open: <span className="text-success font-semibold">3</span>
          </div>
          <div className="px-3 py-1.5 bg-surface border border-border rounded-lg text-xs font-subheading text-text-secondary">
            NIL Budget: <span className="text-text-primary font-semibold">$800K</span>
          </div>
          <div className="px-3 py-1.5 bg-surface border border-border rounded-lg text-xs font-subheading text-text-secondary">
            Conference: <span className="text-text-primary font-semibold">ACC</span>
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

'use client'

import { motion } from 'framer-motion'
import { ProspectCard } from '@/components/prospects/ProspectCard'
import type { Prospect, OrgConfig } from '@/lib/types'

const ORG: OrgConfig = {
  id: 'demo-ut',
  name: 'Texas Longhorns',
  sport: 'football',
  orgType: 'college',
  division: 'D1',
  conference: 'SEC',
  playstyleConfig: { offenseSystem: 'Spread', defenseSystem: '4-3' },
  budgetConfig: { totalScholarships: 85, availableScholarships: 8, nilBudget: 2_000_000 },
}

const PROSPECTS: Prospect[] = [
  {
    id: 'p1', name: 'Ryan Wingo', sport: 'football', orgType: 'college', position: 'WR',
    age: 19, school: 'Missouri (Transfer)', eligibilityRemaining: 3,
    transferPortalStatus: 'entered', height: "6'3\"", weight: 210,
    watchlistStatus: 'Priority Target', priority: 'high',
    nflStats: { receivingYards: 612, receptions: 38 },
  },
  {
    id: 'p2', name: 'Savion Williams', sport: 'football', orgType: 'college', position: 'WR',
    age: 20, school: 'TCU (Transfer)', eligibilityRemaining: 2,
    transferPortalStatus: 'entered', height: "6'5\"", weight: 225,
    watchlistStatus: 'Hot Lead', priority: 'high',
    nflStats: { receivingYards: 891, receptions: 55 },
  },
  {
    id: 'p3', name: 'Kamarion Franklin', sport: 'football', orgType: 'college', position: 'DT',
    age: 20, school: 'LSU (Transfer)', eligibilityRemaining: 3,
    transferPortalStatus: 'entered', height: "6'4\"", weight: 290,
    watchlistStatus: 'Hot Lead',
    nflStats: { tackles: 42, sacks: 7.5 },
  },
  {
    id: 'p4', name: 'Elic Ayomanor', sport: 'football', orgType: 'college', position: 'WR',
    age: 21, school: 'Stanford (Transfer)', eligibilityRemaining: 2,
    transferPortalStatus: 'entered', height: "6'2\"", weight: 205,
    watchlistStatus: 'Warm',
    nflStats: { receivingYards: 1098, receptions: 67 },
  },
  {
    id: 'p5', name: 'Bryce Underwood', sport: 'football', orgType: 'college', position: 'QB',
    age: 18, school: 'Michigan', eligibilityRemaining: 4,
    height: "6'4\"", weight: 213,
    watchlistStatus: 'Monitoring',
  },
  {
    id: 'p6', name: 'Trey Harris', sport: 'football', orgType: 'college', position: 'WR',
    age: 22, school: 'Missouri (Transfer)', eligibilityRemaining: 1,
    transferPortalStatus: 'entered', height: "6'3\"", weight: 218,
    watchlistStatus: 'Offered',
    nflStats: { receivingYards: 1361, receptions: 80 },
  },
]

export default function CollegeFootballDemoPage() {
  return (
    <div className="space-y-6 p-4 lg:p-6 max-w-7xl mx-auto">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }}>
        <div className="flex items-center gap-3 mb-1">
          <span className="text-3xl">🏈</span>
          <h1 className="font-heading text-display-md text-text-primary tracking-wide">
            TEXAS LONGHORNS
          </h1>
        </div>
        <p className="text-text-secondary text-sm font-subheading">
          College Football · Transfer Portal & Recruiting Demo
        </p>
        <div className="flex flex-wrap gap-3 mt-3">
          <div className="px-3 py-1.5 bg-surface border border-border rounded-lg text-xs font-subheading text-text-secondary">
            Scholarships Open: <span className="text-success font-semibold">8</span>
          </div>
          <div className="px-3 py-1.5 bg-surface border border-border rounded-lg text-xs font-subheading text-text-secondary">
            NIL Budget: <span className="text-text-primary font-semibold">$2.0M</span>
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

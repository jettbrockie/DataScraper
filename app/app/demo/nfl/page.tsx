'use client'

import { motion } from 'framer-motion'
import { ProspectCard } from '@/components/prospects/ProspectCard'
import type { Prospect, OrgConfig } from '@/lib/types'
import { Badge } from '@/components/ui/badge'
import { formatCurrency } from '@/lib/utils'

const ORG: OrgConfig = {
  id: 'demo-kc-chiefs',
  name: 'Kansas City Chiefs',
  sport: 'football',
  orgType: 'pro',
  league: 'NFL',
  playstyleConfig: { offenseSystem: 'West Coast', defenseSystem: '4-3' },
  budgetConfig: { capSpace: 28_500_000, deadCap: 9_200_000 },
}

const PROSPECTS: Prospect[] = [
  {
    id: 'p1', name: 'Jordan Addison', sport: 'football', orgType: 'pro', position: 'WR',
    age: 24, currentTeam: 'Minnesota Vikings', contractStatus: 'expiring', aav: 4_100_000,
    capHit: 4_100_000, height: "5'11\"", weight: 173, watchlistStatus: 'Priority Target',
    nflStats: { receivingYards: 911, receptions: 70, yardsPerReception: 13.0 },
  },
  {
    id: 'p2', name: 'Sam LaPorta', sport: 'football', orgType: 'pro', position: 'TE',
    age: 24, currentTeam: 'Detroit Lions', contractStatus: 'active', aav: 2_900_000,
    capHit: 2_900_000, height: "6'3\"", weight: 245, watchlistStatus: 'Hot Lead',
    nflStats: { receptions: 70, receivingYards: 726, yardsPerReception: 10.4 },
  },
  {
    id: 'p3', name: 'Brian Branch', sport: 'football', orgType: 'pro', position: 'S',
    age: 23, currentTeam: 'Detroit Lions', contractStatus: 'active', aav: 2_100_000,
    capHit: 2_100_000, height: "5'11\"", weight: 190, watchlistStatus: 'Monitoring',
    nflStats: { tackles: 87, interceptionsDef: 3 },
  },
  {
    id: 'p4', name: 'Devon Witherspoon', sport: 'football', orgType: 'pro', position: 'CB',
    age: 23, currentTeam: 'Seattle Seahawks', contractStatus: 'active', aav: 2_400_000,
    capHit: 2_400_000, height: "5'11\"", weight: 181, watchlistStatus: 'Monitoring',
    nflStats: { interceptionsDef: 4, tackles: 68 },
  },
  {
    id: 'p5', name: 'Caleb Williams', sport: 'football', orgType: 'pro', position: 'QB',
    age: 22, currentTeam: 'Chicago Bears', contractStatus: 'active', aav: 9_400_000,
    capHit: 9_400_000, height: "6'1\"", weight: 218, watchlistStatus: 'Cold',
    nflStats: { passingYards: 3541, rushingYards: 312 },
  },
  {
    id: 'p6', name: 'Trey Benson', sport: 'football', orgType: 'pro', position: 'RB',
    age: 23, currentTeam: 'Arizona Cardinals', contractStatus: 'active', aav: 950_000,
    capHit: 950_000, height: "6'0\"", weight: 216, watchlistStatus: 'Warm',
    nflStats: { rushingYards: 604, yardsPerCarry: 4.2 },
  },
]

export default function NFLDemoPage() {
  return (
    <div className="space-y-6 p-4 lg:p-6 max-w-7xl mx-auto">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }}>
        <div className="flex items-center gap-3 mb-1">
          <span className="text-3xl">🏈</span>
          <h1 className="font-heading text-display-md text-text-primary tracking-wide">
            KANSAS CITY CHIEFS
          </h1>
        </div>
        <p className="text-text-secondary text-sm font-subheading">
          NFL · Free Agent & Trade Targets Demo
        </p>
        <div className="flex flex-wrap gap-3 mt-3">
          <div className="px-3 py-1.5 bg-surface border border-border rounded-lg text-xs font-subheading text-text-secondary">
            Cap Space: <span className="text-success font-semibold">{formatCurrency(ORG.budgetConfig.capSpace ?? 0)}</span>
          </div>
          <div className="px-3 py-1.5 bg-surface border border-border rounded-lg text-xs font-subheading text-text-secondary">
            Dead Cap: <span className="text-error font-semibold">{formatCurrency(ORG.budgetConfig.deadCap ?? 0)}</span>
          </div>
          <div className="px-3 py-1.5 bg-surface border border-border rounded-lg text-xs font-subheading text-text-secondary">
            Offense: <span className="text-text-primary font-semibold">West Coast</span>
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

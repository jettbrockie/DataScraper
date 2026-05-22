'use client'

import { motion } from 'framer-motion'
import { ProspectCard } from '@/components/prospects/ProspectCard'
import type { Prospect, OrgConfig } from '@/lib/types'
import { formatCurrency } from '@/lib/utils'

const ORG: OrgConfig = {
  id: 'demo-gsw',
  name: 'Golden State Warriors',
  sport: 'basketball',
  orgType: 'pro',
  league: 'NBA',
  playstyleConfig: { offensiveScheme: 'Motion', defensiveScheme: 'Switching', pacePreference: 'Fast Pace' },
  budgetConfig: { capSpaceAmount: 12_000_000, luxuryTaxThreshold: 170_814_000, midLevelException: true },
}

const PROSPECTS: Prospect[] = [
  {
    id: 'p1', name: 'Coby White', sport: 'basketball', orgType: 'pro', position: 'PG',
    age: 24, currentTeam: 'Chicago Bulls', contractStatus: 'expiring', aav: 19_000_000,
    capHit: 19_000_000, height: "6'5\"", weight: 195, watchlistStatus: 'Priority Target',
    nbaStats: { points: 23.6, assists: 5.1, rebounds: 3.8, fgPct: 0.445, threePtPct: 0.401 },
  },
  {
    id: 'p2', name: 'Alperen Şengün', sport: 'basketball', orgType: 'pro', position: 'C',
    age: 22, currentTeam: 'Houston Rockets', contractStatus: 'active', aav: 14_500_000,
    capHit: 14_500_000, height: "6'9\"", weight: 255, watchlistStatus: 'Hot Lead',
    nbaStats: { points: 21.1, rebounds: 9.5, assists: 5.7, fgPct: 0.562, per: 22.8 },
  },
  {
    id: 'p3', name: 'Jalen Williams', sport: 'basketball', orgType: 'pro', position: 'SG',
    age: 23, currentTeam: 'OKC Thunder', contractStatus: 'active', aav: 14_000_000,
    capHit: 14_000_000, height: "6'6\"", weight: 211, watchlistStatus: 'Monitoring',
    nbaStats: { points: 24.3, assists: 5.8, rebounds: 4.5, fgPct: 0.497, bpm: 8.4 },
  },
  {
    id: 'p4', name: 'Cade Cunningham', sport: 'basketball', orgType: 'pro', position: 'PG',
    age: 23, currentTeam: 'Detroit Pistons', contractStatus: 'active', aav: 40_000_000,
    capHit: 40_000_000, height: "6'6\"", weight: 220, watchlistStatus: 'Cold',
    nbaStats: { points: 25.9, assists: 9.2, rebounds: 4.4, fgPct: 0.452 },
  },
  {
    id: 'p5', name: 'Keyonte George', sport: 'basketball', orgType: 'pro', position: 'PG',
    age: 21, currentTeam: 'Utah Jazz', contractStatus: 'active', aav: 4_400_000,
    capHit: 4_400_000, height: "6'4\"", weight: 185, watchlistStatus: 'Warm',
    nbaStats: { points: 17.2, assists: 4.6, rebounds: 3.4, threePtPct: 0.352 },
  },
  {
    id: 'p6', name: 'Kel\'el Ware', sport: 'basketball', orgType: 'pro', position: 'C',
    age: 21, currentTeam: 'Miami Heat', contractStatus: 'active', aav: 4_800_000,
    capHit: 4_800_000, height: "7'0\"", weight: 230, watchlistStatus: 'Monitoring',
    nbaStats: { points: 14.2, rebounds: 9.9, blocks: 2.1, fgPct: 0.617 },
  },
]

export default function NBADemoPage() {
  return (
    <div className="space-y-6 p-4 lg:p-6 max-w-7xl mx-auto">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }}>
        <div className="flex items-center gap-3 mb-1">
          <span className="text-3xl">🏀</span>
          <h1 className="font-heading text-display-md text-text-primary tracking-wide">
            GOLDEN STATE WARRIORS
          </h1>
        </div>
        <p className="text-text-secondary text-sm font-subheading">
          NBA · Free Agent & Trade Targets Demo
        </p>
        <div className="flex flex-wrap gap-3 mt-3">
          <div className="px-3 py-1.5 bg-surface border border-border rounded-lg text-xs font-subheading text-text-secondary">
            Cap Space: <span className="text-success font-semibold">{formatCurrency(ORG.budgetConfig.capSpaceAmount ?? 0)}</span>
          </div>
          <div className="px-3 py-1.5 bg-surface border border-border rounded-lg text-xs font-subheading text-text-secondary">
            MLE Available: <span className="text-text-primary font-semibold">Yes</span>
          </div>
          <div className="px-3 py-1.5 bg-surface border border-border rounded-lg text-xs font-subheading text-text-secondary">
            Scheme: <span className="text-text-primary font-semibold">Motion / Switching</span>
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

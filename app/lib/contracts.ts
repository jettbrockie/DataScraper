import type { ContractStatus, Prospect, League, Sport, RosterPlayer } from './types'

export function formatContractValue(value: number): string {
  if (value >= 1_000_000_000) return `$${(value / 1_000_000_000).toFixed(2)}B`
  if (value >= 1_000_000) return `$${(value / 1_000_000).toFixed(1)}M`
  if (value >= 1_000) return `$${(value / 1_000).toFixed(0)}K`
  return `$${value.toLocaleString()}`
}

export function formatCapHit(capHit: number): string {
  return formatContractValue(capHit)
}

export function getContractStatusLabel(status: ContractStatus, sport: Sport): string {
  const labels: Record<Sport, Partial<Record<ContractStatus, string>>> = {
    football: {
      active: 'Under Contract',
      expiring: 'Expiring (UFA)',
      free_agent: 'Free Agent',
      practice_squad: 'Practice Squad',
      injured_reserve: 'Injured Reserve',
      option_year: 'Option Year',
      minor_league: 'N/A',
    },
    basketball: {
      active: 'Under Contract',
      expiring: 'Expiring',
      free_agent: 'Free Agent',
      practice_squad: 'Two-Way',
      injured_reserve: 'Injured Reserve',
      option_year: 'Player Option',
      minor_league: 'G League',
    },
    baseball: {
      active: 'Under Control',
      expiring: 'Arb Eligible',
      free_agent: 'Free Agent',
      practice_squad: '40-Man (No Options)',
      injured_reserve: 'IL (Injured List)',
      option_year: 'Option Remaining',
      minor_league: 'Minor League Deal',
    },
  }

  return labels[sport]?.[status] ?? status.replace(/_/g, ' ')
}

export function calculateContractComparables(
  prospect: Prospect,
  league: League
): { player: string; value: number; years: number; aav: number }[] {
  // Returns realistic placeholder comps based on position and age
  const age = prospect.age ?? 28
  const position = prospect.position

  if (league === 'NFL') {
    const nflComps: Record<string, { player: string; value: number; years: number; aav: number }[]> = {
      QB: [
        { player: 'Comparable QB 1', value: 215_000_000, years: 5, aav: 43_000_000 },
        { player: 'Comparable QB 2', value: 180_000_000, years: 4, aav: 45_000_000 },
        { player: 'Comparable QB 3', value: 160_000_000, years: 4, aav: 40_000_000 },
      ],
      WR: [
        { player: 'Comparable WR 1', value: 120_000_000, years: 4, aav: 30_000_000 },
        { player: 'Comparable WR 2', value: 100_000_000, years: 4, aav: 25_000_000 },
      ],
      DE: [
        { player: 'Comparable DE 1', value: 98_000_000, years: 4, aav: 24_500_000 },
        { player: 'Comparable DE 2', value: 85_000_000, years: 4, aav: 21_250_000 },
      ],
    }
    return nflComps[position] ?? [
      { player: `Comparable ${position} 1`, value: 60_000_000, years: 3, aav: 20_000_000 },
      { player: `Comparable ${position} 2`, value: 50_000_000, years: 3, aav: 16_700_000 },
    ]
  }

  if (league === 'NBA') {
    return [
      { player: `Comparable ${position} 1`, value: 128_000_000, years: 4, aav: 32_000_000 },
      { player: `Comparable ${position} 2`, value: 104_000_000, years: 4, aav: 26_000_000 },
      { player: `Comparable ${position} 3`, value: 80_000_000, years: 4, aav: 20_000_000 },
    ]
  }

  // MLB
  return [
    { player: `Comparable ${position} 1`, value: 100_000_000, years: 5, aav: 20_000_000 },
    { player: `Comparable ${position} 2`, value: 72_000_000, years: 4, aav: 18_000_000 },
    { player: `Comparable ${position} 3`, value: 56_000_000, years: 4, aav: 14_000_000 },
  ]
}

export function calculateArbitrationEligibility(serviceTime: number): boolean {
  // MLB: 3+ years service time = arbitration eligible
  return serviceTime >= 3
}

export function calculateSuperTwoRisk(serviceTime: number, callUpDate: string): boolean {
  // Super Two: players in top ~22% of service time between 2-3 years get early arb
  // Rough threshold: approximately 2 years + 130 days
  const SUPER_TWO_DAYS = 130
  const yearsInService = Math.floor(serviceTime)
  const daysInCurrentYear = Math.round((serviceTime - yearsInService) * 172) // ~172 service days/year

  if (yearsInService === 2 && daysInCurrentYear >= SUPER_TWO_DAYS) {
    return true
  }

  // Check call-up date — April 1 or earlier often triggers Super Two risk
  try {
    const date = new Date(callUpDate)
    const month = date.getMonth() + 1
    const day = date.getDate()
    if (serviceTime >= 2 && month <= 4 && day <= 5) {
      return true
    }
  } catch {
    // Invalid date
  }

  return false
}

export function getMLBControlYears(serviceTime: number, optionsRemaining: number): number {
  const YEARS_TO_FREE_AGENCY = 6
  const yearsUntilFA = Math.max(0, YEARS_TO_FREE_AGENCY - serviceTime)
  // Control years includes options remaining (can be sent down without outright)
  return Math.min(yearsUntilFA, yearsUntilFA + Math.min(optionsRemaining, 3))
}

export function calculateNFLCapHit(contract: {
  value: number
  years: number
  signing_bonus: number
}): number[] {
  const { value, years, signing_bonus } = contract
  if (years === 0) return [0]

  const prorationPerYear = signing_bonus / years
  const baseYearlySalary = (value - signing_bonus) / years

  return Array.from({ length: years }, (_, i) => {
    // Year 1 cap hit = base salary + bonus proration
    // Simplified: each year gets base + proration
    const yearSalary = baseYearlySalary * (1 + i * 0.05) // 5% escalator
    return Math.round(yearSalary + prorationPerYear)
  })
}

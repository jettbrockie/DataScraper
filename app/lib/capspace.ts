import type { BudgetConfig, RosterPlayer } from './types'

const NBA_CAP_2024 = 140_588_000
const NBA_LUX_TAX_2024 = 170_814_000

export function calculateCapSpace(budgetConfig: BudgetConfig, roster: RosterPlayer[]): number {
  const totalSalaries = roster.reduce((sum, player) => sum + (player.capHit ?? 0), 0)

  // NFL
  if (budgetConfig.capSpace !== undefined) {
    const nflCap = 255_400_000
    return nflCap - totalSalaries - (budgetConfig.deadCap ?? 0)
  }

  // NBA
  if (budgetConfig.capSpaceAmount !== undefined) {
    return NBA_CAP_2024 - totalSalaries
  }

  return 0
}

export function calculateDeadCap(roster: RosterPlayer[]): number {
  return roster.reduce((sum, player) => {
    // Dead cap is typically signing bonus proration remaining for cut players
    const yearsRemaining = player.yearsRemaining ?? 0
    if (player.contractStatus === 'active' && yearsRemaining > 0) {
      const estimatedBonus = (player.capHit ?? 0) * 0.2
      return sum + estimatedBonus * yearsRemaining
    }
    return sum
  }, 0)
}

export function calculateLuxuryTaxImplication(
  roster: RosterPlayer[],
  budgetConfig: BudgetConfig
): { overTax: boolean; amount: number; penalty: number } {
  const totalSalaries = roster.reduce((sum, player) => sum + (player.capHit ?? 0), 0)
  const taxThreshold = budgetConfig.luxuryTaxThreshold ?? NBA_LUX_TAX_2024

  if (totalSalaries <= taxThreshold) {
    return { overTax: false, amount: 0, penalty: 0 }
  }

  const overAmount = totalSalaries - taxThreshold
  const penalty = calculateNBALuxuryTaxPenalty(overAmount)

  return {
    overTax: true,
    amount: overAmount,
    penalty,
  }
}

function calculateNBALuxuryTaxPenalty(overAmount: number): number {
  // NBA luxury tax brackets (2024 rates)
  let penalty = 0
  let remaining = overAmount

  // $0 - $5M over: $1.50 per dollar
  const tier1 = Math.min(remaining, 5_000_000)
  penalty += tier1 * 1.5
  remaining -= tier1

  // $5M - $10M over: $1.75 per dollar
  const tier2 = Math.min(remaining, 5_000_000)
  penalty += tier2 * 1.75
  remaining -= tier2

  // $10M - $15M over: $2.50 per dollar
  const tier3 = Math.min(remaining, 5_000_000)
  penalty += tier3 * 2.5
  remaining -= tier3

  // $15M - $20M over: $3.25 per dollar
  const tier4 = Math.min(remaining, 5_000_000)
  penalty += tier4 * 3.25
  remaining -= tier4

  // $20M+ over: $3.75 per dollar (non-repeater)
  if (remaining > 0) {
    penalty += remaining * 3.75
  }

  return penalty
}

export function getMidLevelExceptionAmount(season: number): number {
  // MLE amounts indexed by season year (approximate)
  const mleAmounts: Record<number, number> = {
    2024: 12_826_000,
    2025: 13_200_000,
    2026: 13_600_000,
  }
  return mleAmounts[season] ?? 12_826_000
}

export function calculateBirdRightsValue(player: RosterPlayer): number {
  // Bird rights allow team to exceed cap to re-sign own player
  // Value is estimated as the difference between max offer and cap-space offer
  const baseValue = player.capHit ?? 0

  if (player.contractStatus === 'expiring' || player.contractStatus === 'free_agent') {
    // Full Bird Rights: 5+ years with team — can sign up to max salary
    if ((player.yearsRemaining ?? 0) >= 5) {
      return baseValue * 0.3 // ~30% premium over non-Bird offer
    }
    // Early Bird Rights: 2 years with team — can offer 175% of prior salary or average salary
    if ((player.yearsRemaining ?? 0) >= 2) {
      return baseValue * 0.15
    }
  }

  return 0
}

export function getNFLCapPenalty(violationAmount: number): number {
  // NFL cap violation penalty tiers
  if (violationAmount <= 0) return 0

  if (violationAmount < 500_000) {
    return violationAmount // Dollar-for-dollar
  } else if (violationAmount < 2_000_000) {
    return violationAmount * 1.5 // 150% penalty
  } else if (violationAmount < 5_000_000) {
    return violationAmount * 2.0 // 200% penalty
  } else {
    return violationAmount * 3.0 // 300% + potential draft pick forfeiture
  }
}

import type { MLBStats } from './types'

export function normalizeExitVelocity(ev: number): { percentile: number; grade: string } {
  // MLB average EV is ~88-89 mph
  if (ev >= 95) return { percentile: 95, grade: 'Elite' }
  if (ev >= 93) return { percentile: 85, grade: 'Great' }
  if (ev >= 91) return { percentile: 70, grade: 'Above Avg' }
  if (ev >= 89) return { percentile: 55, grade: 'Average' }
  if (ev >= 87) return { percentile: 35, grade: 'Below Avg' }
  return { percentile: 15, grade: 'Poor' }
}

export function normalizeBarrelRate(br: number): { percentile: number; grade: string } {
  // MLB average barrel rate is ~7-8%
  if (br >= 18) return { percentile: 95, grade: 'Elite' }
  if (br >= 14) return { percentile: 85, grade: 'Great' }
  if (br >= 10) return { percentile: 70, grade: 'Above Avg' }
  if (br >= 7) return { percentile: 50, grade: 'Average' }
  if (br >= 4) return { percentile: 30, grade: 'Below Avg' }
  return { percentile: 10, grade: 'Poor' }
}

export function normalizeSpinRate(sr: number, pitchType: string): { percentile: number; grade: string } {
  const benchmarks: Record<string, { elite: number; great: number; avg: number; below: number }> = {
    fastball: { elite: 2400, great: 2300, avg: 2200, below: 2100 },
    curveball: { elite: 2900, great: 2700, avg: 2500, below: 2300 },
    slider: { elite: 2700, great: 2500, avg: 2300, below: 2100 },
    changeup: { elite: 1900, great: 1800, avg: 1700, below: 1600 },
    sinker: { elite: 2300, great: 2200, avg: 2100, below: 2000 },
    cutter: { elite: 2500, great: 2400, avg: 2300, below: 2200 },
  }

  const bench = benchmarks[pitchType.toLowerCase()] ?? benchmarks.fastball

  if (sr >= bench.elite) return { percentile: 95, grade: 'Elite' }
  if (sr >= bench.great) return { percentile: 80, grade: 'Great' }
  if (sr >= bench.avg) return { percentile: 55, grade: 'Above Avg' }
  if (sr >= bench.below) return { percentile: 35, grade: 'Average' }
  return { percentile: 15, grade: 'Below Avg' }
}

export function getStatcastGrade(
  value: number,
  metric: string,
  percentile: number
): string {
  if (percentile >= 90) return 'Elite'
  if (percentile >= 75) return 'Great'
  if (percentile >= 60) return 'Above Avg'
  if (percentile >= 40) return 'Average'
  if (percentile >= 25) return 'Below Avg'
  return 'Poor'
}

export function buildRadarChartData(
  mlbStats: MLBStats,
  role: 'hitter' | 'pitcher'
): { metric: string; value: number; max: number }[] {
  if (role === 'hitter') {
    return [
      {
        metric: 'Exit Velocity',
        value: mlbStats.exitVelocity
          ? normalizeExitVelocity(mlbStats.exitVelocity).percentile
          : 50,
        max: 100,
      },
      {
        metric: 'Barrel Rate',
        value: mlbStats.barrelRate
          ? normalizeBarrelRate(mlbStats.barrelRate).percentile
          : 50,
        max: 100,
      },
      {
        metric: 'Hard Hit %',
        value: mlbStats.hardHitRate
          ? Math.min(100, (mlbStats.hardHitRate / 50) * 100)
          : 50,
        max: 100,
      },
      {
        metric: 'Sprint Speed',
        value: mlbStats.sprintSpeed
          ? Math.min(100, ((mlbStats.sprintSpeed - 24) / (31 - 24)) * 100)
          : 50,
        max: 100,
      },
      {
        metric: 'Walk Rate',
        value: mlbStats.walkRate
          ? Math.min(100, (mlbStats.walkRate / 20) * 100)
          : 50,
        max: 100,
      },
      {
        metric: 'K% (inverse)',
        value: mlbStats.strikeoutRate
          ? Math.max(0, 100 - (mlbStats.strikeoutRate / 35) * 100)
          : 50,
        max: 100,
      },
    ]
  }

  // Pitcher
  return [
    {
      metric: 'Velocity',
      value: mlbStats.pitchVelocity
        ? Math.min(100, ((mlbStats.pitchVelocity - 85) / (102 - 85)) * 100)
        : 50,
      max: 100,
    },
    {
      metric: 'Spin Rate',
      value: mlbStats.spinRate
        ? normalizeSpinRate(mlbStats.spinRate, 'fastball').percentile
        : 50,
      max: 100,
    },
    {
      metric: 'K%',
      value: mlbStats.strikeoutsPer9
        ? Math.min(100, (mlbStats.strikeoutsPer9 / 13) * 100)
        : 50,
      max: 100,
    },
    {
      metric: 'BB% (inverse)',
      value: mlbStats.walksPer9
        ? Math.max(0, 100 - (mlbStats.walksPer9 / 6) * 100)
        : 50,
      max: 100,
    },
    {
      metric: 'GB%',
      value: 60, // Placeholder — would come from Statcast
      max: 100,
    },
    {
      metric: 'Whiff%',
      value: mlbStats.whiffRate
        ? Math.min(100, (mlbStats.whiffRate / 40) * 100)
        : 50,
      max: 100,
    },
  ]
}

export function buildPitchMixDisplay(
  pitchMix: Record<string, number>
): { pitch: string; pct: number; color: string }[] {
  const colorMap: Record<string, string> = {
    fastball: '#ef4444',
    sinker: '#f97316',
    cutter: '#eab308',
    curveball: '#3b82f6',
    slider: '#8b5cf6',
    changeup: '#22c55e',
    splitter: '#06b6d4',
    sweeper: '#a855f7',
    knuckleball: '#64748b',
  }

  return Object.entries(pitchMix)
    .sort((a, b) => b[1] - a[1])
    .map(([pitch, pct]) => ({
      pitch: pitch.charAt(0).toUpperCase() + pitch.slice(1),
      pct: Math.round(pct * 10) / 10,
      color: colorMap[pitch.toLowerCase()] ?? '#94a3b8',
    }))
}

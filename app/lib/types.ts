export type Sport = 'football' | 'basketball' | 'baseball'
export type OrgType = 'college' | 'pro'
export type League = 'NFL' | 'NBA' | 'MLB'
export type Division = 'D1' | 'D2' | 'D3' | 'NAIA' | 'JUCO'
export type ContractStatus =
  | 'active'
  | 'expiring'
  | 'free_agent'
  | 'practice_squad'
  | 'injured_reserve'
  | 'minor_league'
  | 'option_year'
export type TransferPortalStatus = 'entered' | 'committed' | 'withdrawn'
export type WatchlistStatus =
  | 'Hot Lead'
  | 'Warm'
  | 'Cold'
  | 'Offered'
  | 'Committed'
  | 'Signed'
  | 'Priority Target'
  | 'Monitoring'
  | 'Offer Extended'
  | 'Negotiating'
  | 'Passed'
  | 'Pre-Draft Contact'
  | 'Drafted'
  | 'Development Track'
export type PipelineStage = string
export type MinorLeagueLevel = 'AAA' | 'AA' | 'A+' | 'A' | 'Rookie'

export interface NFLStats {
  // Passing
  passingYards?: number
  passingTDs?: number
  interceptions?: number
  completionPct?: number
  qbr?: number
  pff?: number
  // Rushing
  rushingYards?: number
  rushingTDs?: number
  yardsPerCarry?: number
  // Receiving
  receptions?: number
  receivingYards?: number
  receivingTDs?: number
  yardsPerReception?: number
  targets?: number
  catchRate?: number
  // Defense
  tackles?: number
  sacks?: number
  forcedFumbles?: number
  interceptionsDef?: number
  passDeflections?: number
  // Special
  pressureRate?: number
  snapCount?: number
  routeWinRate?: number
  // Combine
  fortyYardDash?: number
  verticalLeap?: number
  broadJump?: number
  benchPress?: number
  threeConeDrill?: number
  shuttleRun?: number
  armLength?: number
  handSize?: number
  wonderlic?: number
}

export interface NBAStats {
  points?: number
  rebounds?: number
  assists?: number
  steals?: number
  blocks?: number
  fgPct?: number
  threePtPct?: number
  ftPct?: number
  per?: number
  trueShootingPct?: number
  usageRate?: number
  winShares?: number
  vorp?: number
  bpm?: number
  raptor?: number
  plusMinus?: number
  minutesPerGame?: number
  gamesPlayed?: number
  turnovers?: number
  offensiveRebounds?: number
  defensiveRebounds?: number
  assists_to_turnovers?: number
  contestedShotPct?: number
  drivesPerGame?: number
  threePointAttempts?: number
}

export interface MLBStats {
  // Hitting
  avg?: number
  obp?: number
  slg?: number
  ops?: number
  opsPlus?: number
  wrc?: number
  wrcPlus?: number
  war?: number
  homeRuns?: number
  rbi?: number
  stolenBases?: number
  strikeoutRate?: number
  walkRate?: number
  babip?: number
  iso?: number
  woba?: number
  // Pitching
  era?: number
  fip?: number
  xfip?: number
  whip?: number
  strikeoutsPer9?: number
  walksPer9?: number
  hrsPer9?: number
  era_plus?: number
  saves?: number
  holds?: number
  inningsPitched?: number
  strikeouts?: number
  walks?: number
  // Statcast
  exitVelocity?: number
  launchAngle?: number
  barrelRate?: number
  hardHitRate?: number
  sprintSpeed?: number
  spinRate?: number
  verticalBreak?: number
  horizontalBreak?: number
  pitchVelocity?: number
  chaseRate?: number
  whiffRate?: number
  // Pitch mix
  pitchMix?: Record<string, number>
  // Defensive
  drs?: number
  outs_above_average?: number
  framing?: number
}

export interface BaseballCollegeStats {
  avg?: number
  obp?: number
  slg?: number
  ops?: number
  homeRuns?: number
  rbi?: number
  stolenBases?: number
  era?: number
  whip?: number
  strikeouts?: number
  walks?: number
  inningsPitched?: number
  exitVelocity?: number
  pitchVelocity?: number
  pgRanking?: number
  perfectGameGrade?: string
  draftProjection?: string
  signabilityGrade?: string
  signBonus?: number
}

export interface Prospect {
  id: string
  name: string
  age?: number
  position: string
  sport: Sport
  school?: string
  team?: string
  height?: string
  weight?: number
  hometown?: string
  state?: string
  // College-specific
  eligibilityYear?: string
  eligibilityRemaining?: number
  gpa?: number
  major?: string
  transferPortalStatus?: TransferPortalStatus
  division?: Division
  conference?: string
  scholarshipType?: 'full' | 'partial' | 'preferred_walk_on'
  // Pro-specific
  contractStatus?: ContractStatus
  contractValue?: number
  contractYears?: number
  aav?: number
  capHit?: number
  signingBonus?: number
  serviceTime?: number
  optionsRemaining?: number
  minorLeagueLevel?: MinorLeagueLevel
  // Draft
  draftYear?: number
  draftRound?: number
  draftPick?: number
  draftPickOverall?: number
  projectedDraftRound?: string
  // Stats
  nflStats?: NFLStats
  nbaStats?: NBAStats
  mlbStats?: MLBStats
  collegeBaseballStats?: BaseballCollegeStats
  // Bio
  profileUrl?: string
  imageUrl?: string
  highlights?: string[]
  notes?: string
  // Watchlist
  watchlistStatus?: WatchlistStatus
  pipelineStage?: PipelineStage
  priority?: 'high' | 'medium' | 'low'
  tags?: string[]
  scoutRating?: number
  // Injury
  injuryHistory?: string
  currentInjury?: string
  // Contact
  agentName?: string
  agentContact?: string
  // Timestamps
  createdAt?: string
  updatedAt?: string
  scrapedAt?: string
}

export interface PlaystyleConfig {
  // Football
  offenseSystem?: string
  defenseSystem?: string
  // Baseball
  analyticsApproach?: string
  bullpenPhilosophy?: string
  // Basketball
  pacePreference?: string
  offensiveScheme?: string
  defensiveScheme?: string
  // Draft
  draftRoundFocus?: number[]
  // General
  developmentPhilosophy?: string
  tradePhilosophy?: string
}

export interface BudgetConfig {
  // College
  totalScholarships?: number
  availableScholarships?: number
  recruitingBudget?: number
  nilBudget?: number
  // NFL
  capSpace?: number
  deadCap?: number
  projectedNextYearCap?: number
  scoutingBudget?: number
  // NBA
  capSpaceAmount?: number
  luxuryTaxThreshold?: number
  midLevelException?: boolean
  biAnnualException?: boolean
  // MLB
  cbtThreshold?: number
  currentPayroll?: number
  internationalBonusPool?: number
  draftSlotBudget?: number
  // General
  totalBudget?: number
}

export interface OrgConfig {
  id: string
  name: string
  sport: Sport
  orgType: OrgType
  league?: League
  division?: Division
  conference?: string
  team?: string
  playstyleConfig: PlaystyleConfig
  budgetConfig: BudgetConfig
  rosterPlayers?: RosterPlayer[]
  createdAt?: string
  updatedAt?: string
}

export interface RosterPlayer {
  id: string
  name: string
  position: string
  age?: number
  contractStatus?: ContractStatus
  capHit?: number
  yearsRemaining?: number
  injuryStatus?: string
  minorLeagueLevel?: MinorLeagueLevel
  serviceTime?: number
  optionsRemaining?: number
  eligibilityRemaining?: number
  scholarshipStatus?: string
  stats?: Record<string, number>
  jerseyNumber?: number
  team?: string
}

export interface FitAnalysis {
  fitScore: number
  fitReason: string
  rosterGap: string
  schemeCompatibility: string
  budgetFeasibility: string
  capImpact?: string
  draftValueAssessment?: string
  combineProjection?: string
  capFit?: string
  twoWayEligible?: boolean
  tradeValueNote?: string
  statcastProfile?: string
  serviceTimeStrategy?: string
  cbpImpact?: string
  draftSlotValue?: string
  complianceFlags?: string[]
  nilConsiderations?: string
  eligibilityNote?: string
  redFlags: string[]
  recommendation: 'Priority' | 'Monitor' | 'Pass'
}

export interface PipelineEntry {
  id: string
  prospect: Prospect
  stage: string
  notes?: string
  updatedAt: string
}

export interface ScrapeRequest {
  url?: string
  name?: string
  sport: Sport
  orgType: OrgType
  position?: string
  school?: string
}

export interface ContactLog {
  id: string
  prospectId: string
  date: string
  type: 'call' | 'email' | 'visit' | 'text' | 'meeting'
  summary: string
  staff: string
}

export interface ScoutingReport {
  id: string
  prospectId: string
  content: string
  generatedAt: string
  orgId: string
}

export interface DashboardWidget {
  id: string
  type: string
  title: string
  data: unknown
}

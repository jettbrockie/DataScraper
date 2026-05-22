import Anthropic from '@anthropic-ai/sdk'
import type { Prospect, OrgConfig, FitAnalysis, BudgetConfig, RosterPlayer, League, MLBStats } from './types'

const client = new Anthropic({
  apiKey: process.env.ANTHROPIC_API_KEY,
})

function buildSportContext(prospect: Prospect, orgConfig: OrgConfig): string {
  const { sport, orgType, budgetConfig, playstyleConfig } = orgConfig

  if (sport === 'football' && orgType === 'pro') {
    const cap = budgetConfig.capSpace ?? 0
    const dead = budgetConfig.deadCap ?? 0
    return `
NFL Front Office Context:
- Team: ${orgConfig.name}
- Available Cap Space: $${(cap / 1_000_000).toFixed(1)}M
- Dead Cap: $${(dead / 1_000_000).toFixed(1)}M
- Offense System: ${playstyleConfig.offenseSystem ?? 'West Coast'}
- Defense System: ${playstyleConfig.defenseSystem ?? '4-3'}
- Prospect Contract Status: ${prospect.contractStatus ?? 'unknown'}
- Prospect Cap Hit: ${prospect.capHit ? `$${(prospect.capHit / 1_000_000).toFixed(1)}M` : 'N/A'}
- NFL Stats: ${JSON.stringify(prospect.nflStats ?? {})}
- Combine: 40-yard: ${prospect.nflStats?.fortyYardDash ?? 'N/A'}, Bench: ${prospect.nflStats?.benchPress ?? 'N/A'}, Vertical: ${prospect.nflStats?.verticalLeap ?? 'N/A'}`
  }

  if (sport === 'basketball' && orgType === 'pro') {
    const cap = budgetConfig.capSpaceAmount ?? 0
    const tax = budgetConfig.luxuryTaxThreshold ?? 165_000_000
    return `
NBA Front Office Context:
- Team: ${orgConfig.name}
- Cap Space: $${(cap / 1_000_000).toFixed(1)}M
- Luxury Tax Threshold: $${(tax / 1_000_000).toFixed(1)}M
- Mid-Level Exception Available: ${budgetConfig.midLevelException ? 'Yes' : 'No'}
- Bi-Annual Exception: ${budgetConfig.biAnnualException ? 'Yes' : 'No'}
- Offense Scheme: ${playstyleConfig.offensiveScheme ?? 'Motion'}
- Defense Scheme: ${playstyleConfig.defensiveScheme ?? 'Switching'}
- Pace Preference: ${playstyleConfig.pacePreference ?? 'Fast'}
- Prospect Cap Hit: ${prospect.capHit ? `$${(prospect.capHit / 1_000_000).toFixed(1)}M` : 'N/A'}
- NBA Stats: ${JSON.stringify(prospect.nbaStats ?? {})}`
  }

  if (sport === 'baseball' && orgType === 'pro') {
    const cbt = budgetConfig.cbtThreshold ?? 237_000_000
    const payroll = budgetConfig.currentPayroll ?? 0
    return `
MLB Front Office Context:
- Team: ${orgConfig.name}
- CBT Threshold: $${(cbt / 1_000_000).toFixed(1)}M
- Current Payroll: $${(payroll / 1_000_000).toFixed(1)}M
- CBT Space Remaining: $${((cbt - payroll) / 1_000_000).toFixed(1)}M
- Analytics Approach: ${playstyleConfig.analyticsApproach ?? 'Balanced'}
- Bullpen Philosophy: ${playstyleConfig.bullpenPhilosophy ?? 'Opener-friendly'}
- International Bonus Pool: $${((budgetConfig.internationalBonusPool ?? 0) / 1_000_000).toFixed(1)}M
- Draft Slot Budget: $${((budgetConfig.draftSlotBudget ?? 0) / 1_000_000).toFixed(1)}M
- Service Time: ${prospect.serviceTime ?? 'N/A'} years
- Options Remaining: ${prospect.optionsRemaining ?? 'N/A'}
- Minor League Level: ${prospect.minorLeagueLevel ?? 'N/A'}
- MLB Stats: ${JSON.stringify(prospect.mlbStats ?? {})}`
  }

  if (orgType === 'college') {
    return `
College Program Context:
- Program: ${orgConfig.name}
- Division: ${orgConfig.division ?? 'D1'}
- Conference: ${orgConfig.conference ?? 'Unknown'}
- Available Scholarships: ${budgetConfig.availableScholarships ?? 'N/A'}
- Total Scholarships: ${budgetConfig.totalScholarships ?? 'N/A'}
- NIL Budget: $${((budgetConfig.nilBudget ?? 0) / 1_000).toFixed(0)}K
- Offense System: ${playstyleConfig.offenseSystem ?? 'N/A'}
- Defense System: ${playstyleConfig.defenseSystem ?? 'N/A'}
- Prospect Year: ${prospect.eligibilityYear ?? 'Unknown'}
- Eligibility Remaining: ${prospect.eligibilityRemaining ?? 'Unknown'} years
- Transfer Portal Status: ${prospect.transferPortalStatus ?? 'N/A'}
- GPA: ${prospect.gpa ?? 'N/A'}`
  }

  return `Organization: ${orgConfig.name}, Sport: ${sport}`
}

export async function analyzeFit(
  prospect: Prospect,
  orgConfig: OrgConfig,
  rosterGaps: string[],
  budgetConfig: BudgetConfig
): Promise<FitAnalysis> {
  const sportContext = buildSportContext(prospect, orgConfig)

  const systemPrompt = `You are an elite sports analytics AI for ${orgConfig.name}. Analyze prospect fit and return ONLY valid JSON matching the FitAnalysis schema. Be specific, data-driven, and concise.`

  const userPrompt = `Analyze this prospect's fit:

PROSPECT: ${prospect.name}, ${prospect.position}, Age: ${prospect.age ?? 'N/A'}
School/Team: ${prospect.school ?? prospect.team ?? 'N/A'}
Height/Weight: ${prospect.height ?? 'N/A'} / ${prospect.weight ?? 'N/A'} lbs

${sportContext}

ROSTER GAPS: ${rosterGaps.join(', ') || 'None specified'}

Return JSON with this exact structure:
{
  "fitScore": <0-100 number>,
  "fitReason": "<2-3 sentence summary>",
  "rosterGap": "<specific roster need this fills>",
  "schemeCompatibility": "<how they fit the scheme>",
  "budgetFeasibility": "<financial assessment>",
  "capImpact": "<cap/salary impact if NFL/NBA>",
  "draftValueAssessment": "<draft value if applicable>",
  "combineProjection": "<combine/workout projection if NFL>",
  "capFit": "<detailed cap analysis>",
  "twoWayEligible": <boolean, NBA only>,
  "tradeValueNote": "<trade value context>",
  "statcastProfile": "<Statcast summary if MLB>",
  "serviceTimeStrategy": "<service time notes if MLB>",
  "cbpImpact": "<CBT impact if MLB>",
  "draftSlotValue": "<draft slot analysis if MLB>",
  "complianceFlags": ["<NCAA compliance issues if college>"],
  "nilConsiderations": "<NIL context if college>",
  "eligibilityNote": "<eligibility details if college>",
  "redFlags": ["<concern 1>", "<concern 2>"],
  "recommendation": "<Priority|Monitor|Pass>"
}`

  const response = await client.messages.create({
    model: 'claude-sonnet-4-20250514',
    max_tokens: 1024,
    messages: [{ role: 'user', content: userPrompt }],
    system: systemPrompt,
  })

  const text = response.content[0].type === 'text' ? response.content[0].text : ''

  try {
    const jsonMatch = text.match(/\{[\s\S]*\}/)
    if (jsonMatch) {
      return JSON.parse(jsonMatch[0]) as FitAnalysis
    }
  } catch {
    // fallback
  }

  return {
    fitScore: 50,
    fitReason: 'Analysis unavailable at this time.',
    rosterGap: 'Unknown',
    schemeCompatibility: 'Unknown',
    budgetFeasibility: 'Unknown',
    redFlags: [],
    recommendation: 'Monitor',
  }
}

export async function generateScoutingReport(
  prospect: Prospect,
  notes: string,
  orgContext: OrgConfig
): Promise<AsyncIterable<string>> {
  const sportContext = buildSportContext(prospect, orgContext)

  const stream = client.messages.stream({
    model: 'claude-sonnet-4-20250514',
    max_tokens: 2048,
    system: `You are a professional scout writing detailed scouting reports for ${orgContext.name}. Be specific, analytical, and use data. Format with clear sections using markdown headers.`,
    messages: [
      {
        role: 'user',
        content: `Write a comprehensive scouting report for:

**${prospect.name}** — ${prospect.position}
${prospect.school ?? prospect.team ?? ''} | ${prospect.height ?? ''} ${prospect.weight ? `/ ${prospect.weight} lbs` : ''}

${sportContext}

Scout Notes: ${notes || 'No additional notes provided.'}

Include sections: Executive Summary, Physical Profile, Athletic Ability, Technical Skills, Production Analysis, Fit Assessment, Risk Factors, Recommendation`,
      },
    ],
  })

  async function* generateChunks(): AsyncIterable<string> {
    for await (const event of stream) {
      if (
        event.type === 'content_block_delta' &&
        event.delta.type === 'text_delta'
      ) {
        yield event.delta.text
      }
    }
  }

  return generateChunks()
}

export async function generateComparisonSummary(
  prospects: Prospect[],
  orgConfig: OrgConfig
): Promise<string> {
  const prospectList = prospects
    .map(
      (p, i) =>
        `${i + 1}. ${p.name} (${p.position}, ${p.school ?? p.team ?? 'N/A'}) — Age: ${p.age ?? 'N/A'}`
    )
    .join('\n')

  const response = await client.messages.create({
    model: 'claude-sonnet-4-20250514',
    max_tokens: 1024,
    system: `You are a senior scout for ${orgConfig.name}. Compare prospects objectively and provide a ranked recommendation.`,
    messages: [
      {
        role: 'user',
        content: `Compare these ${orgConfig.sport} prospects for ${orgConfig.name}:

${prospectList}

Provide: ranking with justification, key differentiators, best fit for our system, red flags for each. Be specific and data-driven.`,
      },
    ],
  })

  return response.content[0].type === 'text' ? response.content[0].text : ''
}

export async function generateContractComps(
  prospect: Prospect,
  league: League,
  orgConfig: OrgConfig
): Promise<string> {
  const budgetContext =
    league === 'NFL'
      ? `Cap Space: $${((orgConfig.budgetConfig.capSpace ?? 0) / 1_000_000).toFixed(1)}M`
      : league === 'NBA'
        ? `Cap Space: $${((orgConfig.budgetConfig.capSpaceAmount ?? 0) / 1_000_000).toFixed(1)}M, LuxTax: $${((orgConfig.budgetConfig.luxuryTaxThreshold ?? 0) / 1_000_000).toFixed(1)}M`
        : `CBT Threshold: $${((orgConfig.budgetConfig.cbtThreshold ?? 0) / 1_000_000).toFixed(1)}M, Payroll: $${((orgConfig.budgetConfig.currentPayroll ?? 0) / 1_000_000).toFixed(1)}M`

  const response = await client.messages.create({
    model: 'claude-sonnet-4-20250514',
    max_tokens: 800,
    system: `You are a ${league} contract analyst for ${orgConfig.name}.`,
    messages: [
      {
        role: 'user',
        content: `Provide contract comparables for:
${prospect.name} — ${prospect.position}, Age: ${prospect.age ?? 'N/A'}
Current: ${prospect.contractStatus ?? 'N/A'}, Cap Hit: ${prospect.capHit ? `$${(prospect.capHit / 1_000_000).toFixed(1)}M` : 'N/A'}
${budgetContext}

List 3-4 comparable contracts signed in the last 2 years. Include: player name, years, total value, AAV, and why they compare.`,
      },
    ],
  })

  return response.content[0].type === 'text' ? response.content[0].text : ''
}

export async function generateStatcastSummary(mlbStats: MLBStats): Promise<string> {
  const response = await client.messages.create({
    model: 'claude-sonnet-4-20250514',
    max_tokens: 600,
    system: 'You are an MLB Statcast analyst. Interpret exit velocity, barrel rate, spin rate, and other Statcast metrics in plain language for scouts.',
    messages: [
      {
        role: 'user',
        content: `Summarize this player's Statcast profile:
Exit Velocity: ${mlbStats.exitVelocity ?? 'N/A'} mph
Barrel Rate: ${mlbStats.barrelRate ?? 'N/A'}%
Hard Hit Rate: ${mlbStats.hardHitRate ?? 'N/A'}%
Launch Angle: ${mlbStats.launchAngle ?? 'N/A'}°
Sprint Speed: ${mlbStats.sprintSpeed ?? 'N/A'} ft/s
Spin Rate: ${mlbStats.spinRate ?? 'N/A'} RPM
Pitch Velocity: ${mlbStats.pitchVelocity ?? 'N/A'} mph
Chase Rate: ${mlbStats.chaseRate ?? 'N/A'}%
Whiff Rate: ${mlbStats.whiffRate ?? 'N/A'}%

Provide 2-3 paragraphs covering elite tools, concerns, and how this profile projects.`,
      },
    ],
  })

  return response.content[0].type === 'text' ? response.content[0].text : ''
}

export async function generateServiceTimeStrategy(
  prospect: Prospect,
  rosterConfig: RosterPlayer[]
): Promise<string> {
  const response = await client.messages.create({
    model: 'claude-sonnet-4-20250514',
    max_tokens: 600,
    system: 'You are an MLB service time and roster management expert. Help teams optimize service time decisions to maximize cost-controlled years.',
    messages: [
      {
        role: 'user',
        content: `Analyze service time strategy for:
Player: ${prospect.name}, Position: ${prospect.position}
Current Service Time: ${prospect.serviceTime ?? 0} years
Minor League Level: ${prospect.minorLeagueLevel ?? 'AAA'}
Options Remaining: ${prospect.optionsRemaining ?? 3}

Current roster size: ${rosterConfig.length} players
Key considerations: Super-Two threshold, arbitration eligibility, free agency timeline.

Recommend: optimal call-up timing, projected arb salary, free agency year, and risk/benefit analysis.`,
      },
    ],
  })

  return response.content[0].type === 'text' ? response.content[0].text : ''
}

export async function generateDraftValueAssessment(
  prospect: Prospect,
  pickNumber: number,
  orgConfig: OrgConfig
): Promise<string> {
  const sport = orgConfig.sport
  const league = orgConfig.league

  const slotValue =
    league === 'MLB'
      ? `Draft slot bonus value at pick #${pickNumber}: approximately $${Math.max(100_000, 10_000_000 - pickNumber * 85_000).toLocaleString()}`
      : ''

  const response = await client.messages.create({
    model: 'claude-sonnet-4-20250514',
    max_tokens: 600,
    system: `You are a ${sport} draft analyst for ${orgConfig.name}.`,
    messages: [
      {
        role: 'user',
        content: `Assess draft value for:
${prospect.name} — ${prospect.position}
Draft Pick: #${pickNumber} overall
${slotValue}
Projected Round: ${prospect.projectedDraftRound ?? 'Unknown'}
${sport === 'baseball' ? `Signability: ${prospect.collegeBaseballStats?.signabilityGrade ?? 'Unknown'}\nSign Bonus Expectation: $${prospect.collegeBaseballStats?.signBonus?.toLocaleString() ?? 'N/A'}` : ''}

Is this value-appropriate at pick #${pickNumber}? Would trading up or down make sense? What is the BPA (best player available) consideration?`,
      },
    ],
  })

  return response.content[0].type === 'text' ? response.content[0].text : ''
}

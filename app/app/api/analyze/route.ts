import { NextRequest } from 'next/server'
import { analyzeFit } from '@/lib/claude'
import type { Prospect, OrgConfig, BudgetConfig } from '@/lib/types'

export async function POST(request: NextRequest) {
  try {
    const body = await request.json() as {
      prospect: Prospect
      orgConfig: OrgConfig
      rosterGaps?: string[]
      budgetConfig?: BudgetConfig
    }

    const { prospect, orgConfig, rosterGaps = [], budgetConfig } = body

    if (!prospect || !orgConfig) {
      return Response.json({ error: 'Missing prospect or orgConfig' }, { status: 400 })
    }

    const fitAnalysis = await analyzeFit(
      prospect,
      orgConfig,
      rosterGaps,
      budgetConfig ?? orgConfig.budgetConfig
    )

    return Response.json(fitAnalysis)
  } catch (error) {
    return Response.json(
      { error: error instanceof Error ? error.message : 'Analysis failed' },
      { status: 500 }
    )
  }
}

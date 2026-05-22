import { NextRequest } from 'next/server'
import { generateScoutingReport } from '@/lib/claude'
import type { Prospect, OrgConfig } from '@/lib/types'

export async function POST(request: NextRequest) {
  try {
    const body = await request.json() as {
      prospect: Prospect
      notes?: string
      orgContext: OrgConfig
    }

    const { prospect, notes = '', orgContext } = body

    if (!prospect || !orgContext) {
      return Response.json({ error: 'Missing prospect or orgContext' }, { status: 400 })
    }

    const stream = await generateScoutingReport(prospect, notes, orgContext)

    const encoder = new TextEncoder()
    const readable = new ReadableStream({
      async start(controller) {
        try {
          for await (const chunk of stream) {
            controller.enqueue(encoder.encode(chunk))
          }
          controller.close()
        } catch (error) {
          controller.error(error)
        }
      },
    })

    return new Response(readable, {
      headers: {
        'Content-Type': 'text/plain; charset=utf-8',
        'Transfer-Encoding': 'chunked',
        'Cache-Control': 'no-cache',
        'X-Accel-Buffering': 'no',
      },
    })
  } catch (error) {
    return Response.json(
      { error: error instanceof Error ? error.message : 'Report generation failed' },
      { status: 500 }
    )
  }
}

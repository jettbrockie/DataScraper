'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

export default function HomePage() {
  const router = useRouter()

  useEffect(() => {
    try {
      const orgConfig = localStorage.getItem('scouthq_org_config')
      if (orgConfig) {
        const parsed = JSON.parse(orgConfig)
        if (parsed?.id && parsed?.sport) {
          router.replace('/dashboard')
          return
        }
      }
    } catch {
      // Invalid JSON — clear it
      localStorage.removeItem('scouthq_org_config')
    }
    router.replace('/onboarding')
  }, [router])

  return (
    <div className="min-h-screen bg-background flex items-center justify-center">
      <div className="text-center">
        <h1 className="font-heading text-display-md text-text-primary tracking-widest mb-2">
          SCOUT<span className="text-primary">HQ</span>
        </h1>
        <p className="text-text-muted text-sm font-subheading">Loading...</p>
      </div>
    </div>
  )
}

'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { motion } from 'framer-motion'
import type { OrgConfig } from '@/lib/types'
import { Button } from '@/components/ui/button'
import { Input, Label } from '@/components/ui/input'
import { cn } from '@/lib/utils'
import { Settings, AlertTriangle, Check } from 'lucide-react'
import toast from 'react-hot-toast'

export default function SettingsPage() {
  const router = useRouter()
  const [orgConfig, setOrgConfig] = useState<OrgConfig | null>(null)
  const [name, setName] = useState('')
  const [nilBudget, setNilBudget] = useState('')
  const [capSpace, setCapSpace] = useState('')
  const [capSpaceAmount, setCapSpaceAmount] = useState('')
  const [cbtThreshold, setCbtThreshold] = useState('')
  const [currentPayroll, setCurrentPayroll] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    try {
      const stored = localStorage.getItem('scouthq_org_config')
      if (stored) {
        const config: OrgConfig = JSON.parse(stored)
        setOrgConfig(config)
        setName(config.name)
        setNilBudget(config.budgetConfig.nilBudget ? String(config.budgetConfig.nilBudget / 1000) : '')
        setCapSpace(config.budgetConfig.capSpace ? String(config.budgetConfig.capSpace / 1_000_000) : '')
        setCapSpaceAmount(config.budgetConfig.capSpaceAmount ? String(config.budgetConfig.capSpaceAmount / 1_000_000) : '')
        setCbtThreshold(config.budgetConfig.cbtThreshold ? String(config.budgetConfig.cbtThreshold / 1_000_000) : '')
        setCurrentPayroll(config.budgetConfig.currentPayroll ? String(config.budgetConfig.currentPayroll / 1_000_000) : '')
      }
    } catch {}
  }, [])

  function handleSave() {
    if (!orgConfig) return
    setSaving(true)
    const updated: OrgConfig = {
      ...orgConfig,
      name: name || orgConfig.name,
      budgetConfig: {
        ...orgConfig.budgetConfig,
        nilBudget: nilBudget ? parseFloat(nilBudget) * 1000 : orgConfig.budgetConfig.nilBudget,
        capSpace: capSpace ? parseFloat(capSpace) * 1_000_000 : orgConfig.budgetConfig.capSpace,
        capSpaceAmount: capSpaceAmount ? parseFloat(capSpaceAmount) * 1_000_000 : orgConfig.budgetConfig.capSpaceAmount,
        cbtThreshold: cbtThreshold ? parseFloat(cbtThreshold) * 1_000_000 : orgConfig.budgetConfig.cbtThreshold,
        currentPayroll: currentPayroll ? parseFloat(currentPayroll) * 1_000_000 : orgConfig.budgetConfig.currentPayroll,
      },
      updatedAt: new Date().toISOString(),
    }
    localStorage.setItem('scouthq_org_config', JSON.stringify(updated))
    setOrgConfig(updated)
    toast.success('Settings saved')
    setSaving(false)
  }

  function handleReset() {
    if (!confirm('Reset all settings and prospects? This cannot be undone.')) return
    localStorage.removeItem('scouthq_org_config')
    localStorage.removeItem('scouthq_prospects')
    localStorage.removeItem('scouthq_pipeline')
    router.replace('/onboarding')
  }

  if (!orgConfig) return null

  return (
    <div className="space-y-6 max-w-2xl">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="font-heading text-display-sm text-text-primary tracking-wide flex items-center gap-2">
          <Settings className="h-6 w-6" /> SETTINGS
        </h1>
        <p className="text-text-muted text-sm mt-1">Manage your organization configuration and budget parameters.</p>
      </motion.div>

      {/* Org info */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1, transition: { delay: 0.1 } }}
        className="bg-surface border border-border rounded-xl p-5 space-y-4"
      >
        <h2 className="font-heading text-base text-text-primary tracking-wide">ORGANIZATION</h2>
        <div>
          <Label>Display Name</Label>
          <Input className="mt-1" value={name} onChange={e => setName(e.target.value)} />
        </div>
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <p className="text-text-muted text-xs font-subheading uppercase tracking-wide mb-0.5">Sport</p>
            <p className="text-text-primary capitalize font-subheading">{orgConfig.sport}</p>
          </div>
          <div>
            <p className="text-text-muted text-xs font-subheading uppercase tracking-wide mb-0.5">Type</p>
            <p className="text-text-primary capitalize font-subheading">{orgConfig.orgType}</p>
          </div>
          {orgConfig.league && (
            <div>
              <p className="text-text-muted text-xs font-subheading uppercase tracking-wide mb-0.5">League</p>
              <p className="text-text-primary font-subheading">{orgConfig.league}</p>
            </div>
          )}
          {orgConfig.division && (
            <div>
              <p className="text-text-muted text-xs font-subheading uppercase tracking-wide mb-0.5">Division</p>
              <p className="text-text-primary font-subheading">{orgConfig.division}</p>
            </div>
          )}
        </div>
      </motion.div>

      {/* Budget */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1, transition: { delay: 0.2 } }}
        className="bg-surface border border-border rounded-xl p-5 space-y-4"
      >
        <h2 className="font-heading text-base text-text-primary tracking-wide">BUDGET</h2>
        {orgConfig.league === 'NFL' && (
          <div className="grid grid-cols-2 gap-4">
            <div>
              <Label>Cap Space ($M)</Label>
              <Input className="mt-1" value={capSpace} onChange={e => setCapSpace(e.target.value)} placeholder="28.5" />
            </div>
          </div>
        )}
        {orgConfig.league === 'NBA' && (
          <div>
            <Label>Cap Space ($M)</Label>
            <Input className="mt-1" value={capSpaceAmount} onChange={e => setCapSpaceAmount(e.target.value)} placeholder="12.0" />
          </div>
        )}
        {orgConfig.league === 'MLB' && (
          <div className="grid grid-cols-2 gap-4">
            <div>
              <Label>CBT Threshold ($M)</Label>
              <Input className="mt-1" value={cbtThreshold} onChange={e => setCbtThreshold(e.target.value)} placeholder="237" />
            </div>
            <div>
              <Label>Current Payroll ($M)</Label>
              <Input className="mt-1" value={currentPayroll} onChange={e => setCurrentPayroll(e.target.value)} placeholder="224" />
            </div>
          </div>
        )}
        {orgConfig.orgType === 'college' && (
          <div>
            <Label>NIL Budget ($K)</Label>
            <Input className="mt-1" value={nilBudget} onChange={e => setNilBudget(e.target.value)} placeholder="500" />
          </div>
        )}
      </motion.div>

      {/* Playstyle */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1, transition: { delay: 0.25 } }}
        className="bg-surface border border-border rounded-xl p-5"
      >
        <h2 className="font-heading text-base text-text-primary tracking-wide mb-3">PLAYSTYLE</h2>
        <div className="grid grid-cols-2 gap-4 text-sm">
          {orgConfig.playstyleConfig.offenseSystem && (
            <div>
              <p className="text-text-muted text-xs font-subheading">Offense</p>
              <p className="text-text-primary">{orgConfig.playstyleConfig.offenseSystem}</p>
            </div>
          )}
          {orgConfig.playstyleConfig.defenseSystem && (
            <div>
              <p className="text-text-muted text-xs font-subheading">Defense</p>
              <p className="text-text-primary">{orgConfig.playstyleConfig.defenseSystem}</p>
            </div>
          )}
          {orgConfig.playstyleConfig.analyticsApproach && (
            <div>
              <p className="text-text-muted text-xs font-subheading">Analytics</p>
              <p className="text-text-primary">{orgConfig.playstyleConfig.analyticsApproach}</p>
            </div>
          )}
          {orgConfig.playstyleConfig.offensiveScheme && (
            <div>
              <p className="text-text-muted text-xs font-subheading">Offensive Scheme</p>
              <p className="text-text-primary">{orgConfig.playstyleConfig.offensiveScheme}</p>
            </div>
          )}
        </div>
        <p className="text-text-muted text-xs mt-3">
          To change playstyle settings, run the onboarding wizard again (Reset below).
        </p>
      </motion.div>

      {/* Actions */}
      <div className="flex items-center gap-3">
        <Button onClick={handleSave} isLoading={saving} className="gap-2">
          <Check className="h-4 w-4" /> Save Changes
        </Button>
        <Button
          variant="danger"
          onClick={handleReset}
          className="gap-2"
        >
          <AlertTriangle className="h-4 w-4" /> Reset Organization
        </Button>
      </div>
    </div>
  )
}

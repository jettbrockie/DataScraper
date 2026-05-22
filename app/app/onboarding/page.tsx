'use client'

import { useState, useCallback } from 'react'
import { useRouter } from 'next/navigation'
import { motion, AnimatePresence } from 'framer-motion'
import { Button } from '@/components/ui/button'
import { Input, Label } from '@/components/ui/input'
import { StepIndicator } from '@/components/onboarding/StepIndicator'
import { cn } from '@/lib/utils'
import type { OrgConfig, Sport, OrgType, League, Division } from '@/lib/types'
import {
  Building2, Trophy, ChevronRight, ChevronLeft,
  Target, SkipForward, Upload, Check
} from 'lucide-react'
import toast from 'react-hot-toast'

const NFL_TEAMS = [
  'Arizona Cardinals','Atlanta Falcons','Baltimore Ravens','Buffalo Bills',
  'Carolina Panthers','Chicago Bears','Cincinnati Bengals','Cleveland Browns',
  'Dallas Cowboys','Denver Broncos','Detroit Lions','Green Bay Packers',
  'Houston Texans','Indianapolis Colts','Jacksonville Jaguars','Kansas City Chiefs',
  'Las Vegas Raiders','Los Angeles Chargers','Los Angeles Rams','Miami Dolphins',
  'Minnesota Vikings','New England Patriots','New Orleans Saints','New York Giants',
  'New York Jets','Philadelphia Eagles','Pittsburgh Steelers','San Francisco 49ers',
  'Seattle Seahawks','Tampa Bay Buccaneers','Tennessee Titans','Washington Commanders'
]

const NBA_TEAMS = [
  'Atlanta Hawks','Boston Celtics','Brooklyn Nets','Charlotte Hornets',
  'Chicago Bulls','Cleveland Cavaliers','Dallas Mavericks','Denver Nuggets',
  'Detroit Pistons','Golden State Warriors','Houston Rockets','Indiana Pacers',
  'Los Angeles Clippers','Los Angeles Lakers','Memphis Grizzlies','Miami Heat',
  'Milwaukee Bucks','Minnesota Timberwolves','New Orleans Pelicans','New York Knicks',
  'Oklahoma City Thunder','Orlando Magic','Philadelphia 76ers','Phoenix Suns',
  'Portland Trail Blazers','Sacramento Kings','San Antonio Spurs','Toronto Raptors',
  'Utah Jazz','Washington Wizards'
]

const MLB_TEAMS = [
  'Arizona Diamondbacks','Atlanta Braves','Baltimore Orioles','Boston Red Sox',
  'Chicago Cubs','Chicago White Sox','Cincinnati Reds','Cleveland Guardians',
  'Colorado Rockies','Detroit Tigers','Houston Astros','Kansas City Royals',
  'Los Angeles Angels','Los Angeles Dodgers','Miami Marlins','Milwaukee Brewers',
  'Minnesota Twins','New York Mets','New York Yankees','Oakland Athletics',
  'Philadelphia Phillies','Pittsburgh Pirates','San Diego Padres','San Francisco Giants',
  'Seattle Mariners','St. Louis Cardinals','Tampa Bay Rays','Texas Rangers',
  'Toronto Blue Jays','Washington Nationals'
]

const OFFENSE_SYSTEMS_FOOTBALL = ['Spread','West Coast','Air Raid','Pro Style','Option','Run & Shoot','Power Run']
const DEFENSE_SYSTEMS_FOOTBALL = ['4-3','3-4','4-2-5 Nickel','3-3-5 Stack','Cover 2 Tampa','Multiple']
const OFFENSE_SYSTEMS_BASKETBALL = ['Motion','Pick & Roll Heavy','Isolation','Transition','Princeton','Flex','BLOB/SLOB Oriented']
const DEFENSE_SYSTEMS_BASKETBALL = ['Man-to-Man','Zone (2-3)','Switching','Packline','Hedge & Recover','Drop Coverage']
const ANALYTICS_APPROACHES = ['Heavy Analytics','Balanced','Traditional Scouting Focus','Hybrid']
const BULLPEN_PHILOSOPHIES = ['Opener-Friendly','Traditional Closer','Committee Approach','High Leverage First','Matchup-Based']

const STEPS = [
  { label: 'Org Type' },
  { label: 'Sport' },
  { label: 'League/Division' },
  { label: 'Playstyle' },
  { label: 'Budget' },
  { label: 'Roster' },
]

const slideVariants = {
  enterRight: { x: 60, opacity: 0 },
  center: { x: 0, opacity: 1 },
  exitLeft: { x: -60, opacity: 0 },
  enterLeft: { x: -60, opacity: 0 },
  exitRight: { x: 60, opacity: 0 },
}

export default function OnboardingPage() {
  const router = useRouter()
  const [step, setStep] = useState(0)
  const [direction, setDirection] = useState<'forward' | 'back'>('forward')
  const [saving, setSaving] = useState(false)

  const [orgType, setOrgType] = useState<OrgType | null>(null)
  const [sport, setSport] = useState<Sport | null>(null)
  const [league, setLeague] = useState<League | null>(null)
  const [division, setDivision] = useState<Division | null>(null)
  const [conference, setConference] = useState('')
  const [team, setTeam] = useState('')
  const [orgName, setOrgName] = useState('')

  const [offenseSystem, setOffenseSystem] = useState('')
  const [defenseSystem, setDefenseSystem] = useState('')
  const [analyticsApproach, setAnalyticsApproach] = useState('')
  const [bullpenPhilosophy, setBullpenPhilosophy] = useState('')
  const [pacePreference, setPacePreference] = useState('')
  const [draftRoundFocus, setDraftRoundFocus] = useState<string>('')

  const [capSpace, setCapSpace] = useState('')
  const [deadCap, setDeadCap] = useState('')
  const [capSpaceAmount, setCapSpaceAmount] = useState('')
  const [luxuryTaxThreshold, setLuxuryTaxThreshold] = useState('')
  const [midLevelException, setMidLevelException] = useState(false)
  const [cbtThreshold, setCbtThreshold] = useState('237')
  const [currentPayroll, setCurrentPayroll] = useState('')
  const [totalScholarships, setTotalScholarships] = useState('')
  const [availableScholarships, setAvailableScholarships] = useState('')
  const [nilBudget, setNilBudget] = useState('')

  const goNext = useCallback(() => {
    setDirection('forward')
    setStep(s => Math.min(s + 1, STEPS.length - 1))
  }, [])

  const goBack = useCallback(() => {
    setDirection('back')
    setStep(s => Math.max(s - 1, 0))
  }, [])

  const canAdvance = useCallback((): boolean => {
    if (step === 0) return orgType !== null
    if (step === 1) return sport !== null
    if (step === 2) {
      if (orgType === 'pro') return team !== '' && league !== null
      return division !== null
    }
    return true
  }, [step, orgType, sport, team, league, division])

  const handleComplete = useCallback(async () => {
    if (!orgType || !sport) return
    setSaving(true)

    const config: OrgConfig = {
      id: `org_${Date.now()}`,
      name: orgName || team || 'My Organization',
      sport,
      orgType,
      league: league ?? undefined,
      division: division ?? undefined,
      conference: conference || undefined,
      team: team || undefined,
      playstyleConfig: {
        offenseSystem: offenseSystem || undefined,
        defenseSystem: defenseSystem || undefined,
        analyticsApproach: analyticsApproach || undefined,
        bullpenPhilosophy: bullpenPhilosophy || undefined,
        pacePreference: pacePreference || undefined,
        draftRoundFocus: draftRoundFocus
          ? draftRoundFocus.split(',').map(n => parseInt(n.trim())).filter(Boolean)
          : undefined,
      },
      budgetConfig: {
        capSpace: capSpace ? parseFloat(capSpace) * 1_000_000 : undefined,
        deadCap: deadCap ? parseFloat(deadCap) * 1_000_000 : undefined,
        capSpaceAmount: capSpaceAmount ? parseFloat(capSpaceAmount) * 1_000_000 : undefined,
        luxuryTaxThreshold: luxuryTaxThreshold ? parseFloat(luxuryTaxThreshold) * 1_000_000 : undefined,
        midLevelException,
        cbtThreshold: cbtThreshold ? parseFloat(cbtThreshold) * 1_000_000 : undefined,
        currentPayroll: currentPayroll ? parseFloat(currentPayroll) * 1_000_000 : undefined,
        totalScholarships: totalScholarships ? parseInt(totalScholarships) : undefined,
        availableScholarships: availableScholarships ? parseInt(availableScholarships) : undefined,
        nilBudget: nilBudget ? parseFloat(nilBudget) * 1_000 : undefined,
      },
      createdAt: new Date().toISOString(),
    }

    localStorage.setItem('scouthq_org_config', JSON.stringify(config))
    toast.success('Organization configured!')
    router.push('/dashboard')
    setSaving(false)
  }, [
    orgType, sport, orgName, team, league, division, conference,
    offenseSystem, defenseSystem, analyticsApproach, bullpenPhilosophy,
    pacePreference, draftRoundFocus, capSpace, deadCap, capSpaceAmount,
    luxuryTaxThreshold, midLevelException, cbtThreshold, currentPayroll,
    totalScholarships, availableScholarships, nilBudget, router
  ])

  return (
    <div className="min-h-screen bg-background flex flex-col items-center justify-center p-6">
      <div className="w-full max-w-2xl">
        {/* Logo */}
        <div className="text-center mb-8">
          <h1 className="font-heading text-display-sm text-text-primary tracking-widest">
            SCOUT<span className="text-primary">HQ</span>
          </h1>
          <p className="text-text-muted text-sm mt-1 font-subheading">Elite Sports Intelligence Platform</p>
        </div>

        {/* Step indicator */}
        <div className="flex justify-center mb-8">
          <StepIndicator steps={STEPS} currentStep={step} />
        </div>

        {/* Step content */}
        <div className="bg-surface border border-border rounded-xl p-8 shadow-card min-h-[400px] flex flex-col">
          <AnimatePresence mode="wait" initial={false}>
            <motion.div
              key={step}
              initial={direction === 'forward' ? 'enterRight' : 'enterLeft'}
              animate="center"
              exit={direction === 'forward' ? 'exitLeft' : 'exitRight'}
              variants={slideVariants}
              transition={{ duration: 0.25, ease: 'easeOut' }}
              className="flex-1"
            >
              {step === 0 && (
                <div>
                  <h2 className="font-heading text-display-sm text-text-primary mb-2">ORGANIZATION TYPE</h2>
                  <p className="text-text-secondary text-sm mb-6">What type of organization are you setting up?</p>
                  <div className="grid grid-cols-2 gap-4">
                    {[
                      { value: 'college' as OrgType, label: 'College Program', desc: 'NCAA D1/D2/D3, NAIA, JUCO recruiting & roster management', icon: '🎓' },
                      { value: 'pro' as OrgType, label: 'Professional Organization', desc: 'NFL, NBA, or MLB front office scouting & cap management', icon: '🏆' },
                    ].map(opt => (
                      <button
                        key={opt.value}
                        onClick={() => setOrgType(opt.value)}
                        className={cn(
                          'p-6 rounded-lg border-2 text-left transition-all duration-200 hover:border-primary group',
                          orgType === opt.value
                            ? 'border-primary bg-primary/10'
                            : 'border-border bg-surface-elevated'
                        )}
                      >
                        <div className="text-3xl mb-3">{opt.icon}</div>
                        <div className="font-subheading font-semibold text-text-primary text-lg mb-1">{opt.label}</div>
                        <div className="text-text-muted text-sm">{opt.desc}</div>
                        {orgType === opt.value && (
                          <div className="mt-3 flex items-center gap-1 text-primary text-sm">
                            <Check className="h-4 w-4" /> Selected
                          </div>
                        )}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {step === 1 && (
                <div>
                  <h2 className="font-heading text-display-sm text-text-primary mb-2">SELECT SPORT</h2>
                  <p className="text-text-secondary text-sm mb-6">Which sport does your organization focus on?</p>
                  <div className="grid grid-cols-3 gap-4">
                    {[
                      { value: 'football' as Sport, label: 'Football', emoji: '🏈', color: 'text-football-text border-football-border bg-football-bg' },
                      { value: 'basketball' as Sport, label: 'Basketball', emoji: '🏀', color: 'text-basketball-text border-basketball-border bg-basketball-bg' },
                      { value: 'baseball' as Sport, label: 'Baseball', emoji: '⚾', color: 'text-baseball-text border-baseball-border bg-baseball-bg' },
                    ].map(opt => (
                      <button
                        key={opt.value}
                        onClick={() => {
                          setSport(opt.value)
                          if (opt.value === 'football' && orgType === 'pro') setLeague('NFL')
                          if (opt.value === 'basketball' && orgType === 'pro') setLeague('NBA')
                          if (opt.value === 'baseball' && orgType === 'pro') setLeague('MLB')
                        }}
                        className={cn(
                          'p-6 rounded-lg border-2 text-center transition-all duration-200 hover:border-primary',
                          sport === opt.value ? `border-primary ${opt.color}` : 'border-border bg-surface-elevated'
                        )}
                      >
                        <div className="text-4xl mb-3">{opt.emoji}</div>
                        <div className="font-heading text-xl text-text-primary tracking-wide">{opt.label}</div>
                        {sport === opt.value && (
                          <div className="mt-2 flex items-center justify-center gap-1 text-primary text-xs font-subheading">
                            <Check className="h-3 w-3" /> Selected
                          </div>
                        )}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {step === 2 && (
                <div>
                  <h2 className="font-heading text-display-sm text-text-primary mb-2">
                    {orgType === 'pro' ? 'SELECT TEAM' : 'DIVISION & CONFERENCE'}
                  </h2>
                  <p className="text-text-secondary text-sm mb-6">
                    {orgType === 'pro' ? 'Choose your team' : 'Set your division and conference'}
                  </p>
                  {orgType === 'pro' ? (
                    <div className="space-y-4">
                      <div>
                        <Label htmlFor="team-select">Team</Label>
                        <select
                          id="team-select"
                          value={team}
                          onChange={e => {
                            setTeam(e.target.value)
                            setOrgName(e.target.value)
                          }}
                          className="mt-1 flex h-9 w-full rounded border border-border bg-surface px-3 py-1 text-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-primary"
                        >
                          <option value="">Select team...</option>
                          {sport === 'football' && NFL_TEAMS.map(t => <option key={t} value={t}>{t}</option>)}
                          {sport === 'basketball' && NBA_TEAMS.map(t => <option key={t} value={t}>{t}</option>)}
                          {sport === 'baseball' && MLB_TEAMS.map(t => <option key={t} value={t}>{t}</option>)}
                        </select>
                      </div>
                    </div>
                  ) : (
                    <div className="space-y-4">
                      <div>
                        <Label>Division</Label>
                        <div className="mt-2 flex flex-wrap gap-2">
                          {(['D1', 'D2', 'D3', 'NAIA', 'JUCO'] as Division[]).map(d => (
                            <button
                              key={d}
                              onClick={() => setDivision(d)}
                              className={cn(
                                'px-4 py-2 rounded border font-subheading font-semibold text-sm uppercase tracking-wide transition-all',
                                division === d
                                  ? 'border-primary bg-primary/10 text-primary'
                                  : 'border-border text-text-secondary hover:border-primary'
                              )}
                            >{d}</button>
                          ))}
                        </div>
                      </div>
                      <div>
                        <Label htmlFor="conf">Conference</Label>
                        <Input
                          id="conf"
                          className="mt-1"
                          placeholder="e.g. SEC, Big Ten, ACC..."
                          value={conference}
                          onChange={e => setConference(e.target.value)}
                        />
                      </div>
                      <div>
                        <Label htmlFor="org-name">Program Name</Label>
                        <Input
                          id="org-name"
                          className="mt-1"
                          placeholder="e.g. University of Texas Longhorns"
                          value={orgName}
                          onChange={e => setOrgName(e.target.value)}
                        />
                      </div>
                    </div>
                  )}
                </div>
              )}

              {step === 3 && (
                <div>
                  <h2 className="font-heading text-display-sm text-text-primary mb-2">PLAYSTYLE CONFIG</h2>
                  <p className="text-text-secondary text-sm mb-6">Configure your system so AI analysis matches your scheme.</p>
                  <div className="space-y-4">
                    {sport === 'football' && (
                      <>
                        <div>
                          <Label>Offensive System</Label>
                          <div className="mt-2 flex flex-wrap gap-2">
                            {OFFENSE_SYSTEMS_FOOTBALL.map(s => (
                              <button key={s} onClick={() => setOffenseSystem(s)}
                                className={cn('px-3 py-1.5 rounded border text-sm font-subheading transition-all',
                                  offenseSystem === s ? 'border-primary bg-primary/10 text-primary' : 'border-border text-text-secondary hover:border-primary'
                                )}>{s}</button>
                            ))}
                          </div>
                        </div>
                        <div>
                          <Label>Defensive System</Label>
                          <div className="mt-2 flex flex-wrap gap-2">
                            {DEFENSE_SYSTEMS_FOOTBALL.map(s => (
                              <button key={s} onClick={() => setDefenseSystem(s)}
                                className={cn('px-3 py-1.5 rounded border text-sm font-subheading transition-all',
                                  defenseSystem === s ? 'border-primary bg-primary/10 text-primary' : 'border-border text-text-secondary hover:border-primary'
                                )}>{s}</button>
                            ))}
                          </div>
                        </div>
                      </>
                    )}
                    {sport === 'basketball' && (
                      <>
                        <div>
                          <Label>Offensive Scheme</Label>
                          <div className="mt-2 flex flex-wrap gap-2">
                            {OFFENSE_SYSTEMS_BASKETBALL.map(s => (
                              <button key={s} onClick={() => setOffenseSystem(s)}
                                className={cn('px-3 py-1.5 rounded border text-sm font-subheading transition-all',
                                  offenseSystem === s ? 'border-primary bg-primary/10 text-primary' : 'border-border text-text-secondary hover:border-primary'
                                )}>{s}</button>
                            ))}
                          </div>
                        </div>
                        <div>
                          <Label>Defensive Scheme</Label>
                          <div className="mt-2 flex flex-wrap gap-2">
                            {DEFENSE_SYSTEMS_BASKETBALL.map(s => (
                              <button key={s} onClick={() => setDefenseSystem(s)}
                                className={cn('px-3 py-1.5 rounded border text-sm font-subheading transition-all',
                                  defenseSystem === s ? 'border-primary bg-primary/10 text-primary' : 'border-border text-text-secondary hover:border-primary'
                                )}>{s}</button>
                            ))}
                          </div>
                        </div>
                        <div>
                          <Label>Pace Preference</Label>
                          <div className="mt-2 flex flex-wrap gap-2">
                            {['Fast Pace', 'Deliberate', 'Balanced'].map(s => (
                              <button key={s} onClick={() => setPacePreference(s)}
                                className={cn('px-3 py-1.5 rounded border text-sm font-subheading transition-all',
                                  pacePreference === s ? 'border-primary bg-primary/10 text-primary' : 'border-border text-text-secondary hover:border-primary'
                                )}>{s}</button>
                            ))}
                          </div>
                        </div>
                      </>
                    )}
                    {sport === 'baseball' && (
                      <>
                        <div>
                          <Label>Analytics Approach</Label>
                          <div className="mt-2 flex flex-wrap gap-2">
                            {ANALYTICS_APPROACHES.map(s => (
                              <button key={s} onClick={() => setAnalyticsApproach(s)}
                                className={cn('px-3 py-1.5 rounded border text-sm font-subheading transition-all',
                                  analyticsApproach === s ? 'border-primary bg-primary/10 text-primary' : 'border-border text-text-secondary hover:border-primary'
                                )}>{s}</button>
                            ))}
                          </div>
                        </div>
                        <div>
                          <Label>Bullpen Philosophy</Label>
                          <div className="mt-2 flex flex-wrap gap-2">
                            {BULLPEN_PHILOSOPHIES.map(s => (
                              <button key={s} onClick={() => setBullpenPhilosophy(s)}
                                className={cn('px-3 py-1.5 rounded border text-sm font-subheading transition-all',
                                  bullpenPhilosophy === s ? 'border-primary bg-primary/10 text-primary' : 'border-border text-text-secondary hover:border-primary'
                                )}>{s}</button>
                            ))}
                          </div>
                        </div>
                        <div>
                          <Label htmlFor="draft-rounds">Draft Round Focus (comma-separated)</Label>
                          <Input
                            id="draft-rounds"
                            className="mt-1"
                            placeholder="e.g. 1, 2, 3, 4"
                            value={draftRoundFocus}
                            onChange={e => setDraftRoundFocus(e.target.value)}
                          />
                        </div>
                      </>
                    )}
                  </div>
                </div>
              )}

              {step === 4 && (
                <div>
                  <h2 className="font-heading text-display-sm text-text-primary mb-2">BUDGET SETUP</h2>
                  <p className="text-text-secondary text-sm mb-6">Configure financial parameters for accurate AI analysis.</p>
                  <div className="space-y-4">
                    {league === 'NFL' && (
                      <>
                        <div className="grid grid-cols-2 gap-4">
                          <div>
                            <Label>Cap Space Available ($M)</Label>
                            <Input className="mt-1" placeholder="61.6" value={capSpace} onChange={e => setCapSpace(e.target.value)} />
                          </div>
                          <div>
                            <Label>Dead Cap ($M)</Label>
                            <Input className="mt-1" placeholder="12.4" value={deadCap} onChange={e => setDeadCap(e.target.value)} />
                          </div>
                        </div>
                      </>
                    )}
                    {league === 'NBA' && (
                      <>
                        <div className="grid grid-cols-2 gap-4">
                          <div>
                            <Label>Cap Space ($M)</Label>
                            <Input className="mt-1" placeholder="17.6" value={capSpaceAmount} onChange={e => setCapSpaceAmount(e.target.value)} />
                          </div>
                          <div>
                            <Label>Luxury Tax Threshold ($M)</Label>
                            <Input className="mt-1" placeholder="170.8" value={luxuryTaxThreshold} onChange={e => setLuxuryTaxThreshold(e.target.value)} />
                          </div>
                        </div>
                        <div className="flex items-center gap-3">
                          <button
                            onClick={() => setMidLevelException(!midLevelException)}
                            className={cn('h-5 w-9 rounded-full transition-colors', midLevelException ? 'bg-primary' : 'bg-border')}
                          >
                            <div className={cn('h-4 w-4 rounded-full bg-white mx-0.5 transition-transform', midLevelException ? 'translate-x-4' : 'translate-x-0')} />
                          </button>
                          <Label>Mid-Level Exception Available</Label>
                        </div>
                      </>
                    )}
                    {league === 'MLB' && (
                      <>
                        <div className="grid grid-cols-2 gap-4">
                          <div>
                            <Label>CBT Threshold ($M)</Label>
                            <Input className="mt-1" placeholder="237" value={cbtThreshold} onChange={e => setCbtThreshold(e.target.value)} />
                          </div>
                          <div>
                            <Label>Current Payroll ($M)</Label>
                            <Input className="mt-1" placeholder="224" value={currentPayroll} onChange={e => setCurrentPayroll(e.target.value)} />
                          </div>
                        </div>
                      </>
                    )}
                    {orgType === 'college' && (
                      <>
                        <div className="grid grid-cols-2 gap-4">
                          <div>
                            <Label>Total Scholarships</Label>
                            <Input className="mt-1" placeholder="85" value={totalScholarships} onChange={e => setTotalScholarships(e.target.value)} />
                          </div>
                          <div>
                            <Label>Available Scholarships</Label>
                            <Input className="mt-1" placeholder="12" value={availableScholarships} onChange={e => setAvailableScholarships(e.target.value)} />
                          </div>
                        </div>
                        <div>
                          <Label>NIL Budget ($K)</Label>
                          <Input className="mt-1" placeholder="500" value={nilBudget} onChange={e => setNilBudget(e.target.value)} />
                        </div>
                      </>
                    )}
                  </div>
                </div>
              )}

              {step === 5 && (
                <div>
                  <h2 className="font-heading text-display-sm text-text-primary mb-2">ROSTER IMPORT</h2>
                  <p className="text-text-secondary text-sm mb-6">Import your current roster via CSV or skip to start fresh.</p>
                  <div className="border-2 border-dashed border-border rounded-lg p-12 text-center hover:border-primary transition-colors cursor-pointer group">
                    <Upload className="h-10 w-10 text-text-muted mx-auto mb-3 group-hover:text-primary transition-colors" />
                    <p className="text-text-secondary font-subheading font-semibold">Drop CSV file here or click to upload</p>
                    <p className="text-text-muted text-sm mt-1">Columns: name, position, age, cap_hit, contract_status</p>
                  </div>
                  <div className="mt-4 p-4 bg-surface-elevated rounded-lg border border-border">
                    <p className="text-text-secondary text-sm">
                      You can also add roster players manually from the Roster page after setup.
                    </p>
                  </div>
                </div>
              )}
            </motion.div>
          </AnimatePresence>

          {/* Navigation */}
          <div className="flex items-center justify-between pt-6 mt-6 border-t border-border">
            <Button
              variant="outline"
              onClick={goBack}
              disabled={step === 0}
              className="gap-2"
            >
              <ChevronLeft className="h-4 w-4" /> Back
            </Button>
            <span className="text-text-muted text-xs font-subheading">
              Step {step + 1} of {STEPS.length}
            </span>
            {step < STEPS.length - 1 ? (
              <Button
                onClick={goNext}
                disabled={!canAdvance()}
                className="gap-2"
              >
                {step === 4 ? 'Continue' : 'Next'} <ChevronRight className="h-4 w-4" />
              </Button>
            ) : (
              <div className="flex gap-2">
                <Button variant="outline" onClick={handleComplete} disabled={saving}>
                  <SkipForward className="h-4 w-4 mr-1" /> Skip & Finish
                </Button>
                <Button onClick={handleComplete} isLoading={saving}>
                  {saving ? 'Setting up...' : 'Complete Setup'}
                </Button>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

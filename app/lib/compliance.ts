import type { Prospect, OrgConfig, Sport, Division } from './types'

export function checkNILCompliance(prospect: Prospect): string[] {
  const flags: string[] = []

  if (prospect.transferPortalStatus === 'entered') {
    flags.push('Prospect is in transfer portal — verify NIL transfer rules under current NCAA guidelines')
  }

  if (prospect.eligibilityRemaining === 0) {
    flags.push('No remaining eligibility — NIL deal cannot include recruiting inducements')
  }

  if (prospect.gpa !== undefined && prospect.gpa < 2.0) {
    flags.push('GPA below 2.0 — academic eligibility risk may affect NIL deal enforceability')
  }

  if (!prospect.school) {
    flags.push('Prospect school not confirmed — NIL collective coordination rules vary by institution')
  }

  return flags
}

export function checkContactRules(prospect: Prospect, orgConfig: OrgConfig): string[] {
  const flags: string[] = []
  const division = orgConfig.division ?? 'D1'

  if (division === 'D1') {
    if (prospect.eligibilityYear === 'FR') {
      flags.push('Dead Period restrictions may apply for freshman prospects during certain calendar windows')
    }
    if (prospect.transferPortalStatus === 'entered') {
      flags.push('Transfer portal — direct contact permitted immediately upon portal entry under current rules')
    }
  }

  if (division === 'D2' || division === 'D3') {
    flags.push(`${division} contact rules differ from D1 — verify recruiting calendar with compliance office`)
  }

  if (division === 'JUCO') {
    flags.push('JUCO prospects — no dead period; open contact year-round within NJCAA guidelines')
  }

  if (prospect.sport === 'football' && orgConfig.sport === 'football') {
    flags.push('Football-specific: Official visit timing subject to calendar year restrictions')
  }

  return flags
}

export function getContactPeriods(
  sport: Sport,
  division: Division
): { start: string; end: string; type: string }[] {
  if (division !== 'D1') {
    return [
      { start: 'Year-round', end: '', type: 'Open Contact (non-D1)' },
    ]
  }

  const periods: Record<Sport, { start: string; end: string; type: string }[]> = {
    football: [
      { start: '2024-04-01', end: '2024-04-15', type: 'Evaluation Period' },
      { start: '2024-04-16', end: '2024-05-31', type: 'Quiet Period' },
      { start: '2024-06-01', end: '2024-07-31', type: 'Dead Period' },
      { start: '2024-08-01', end: '2024-11-30', type: 'Evaluation Period' },
      { start: '2024-12-01', end: '2024-12-20', type: 'Contact Period' },
      { start: '2024-12-21', end: '2025-01-15', type: 'Dead Period' },
    ],
    basketball: [
      { start: '2024-04-25', end: '2024-05-15', type: 'Evaluation Period' },
      { start: '2024-05-16', end: '2024-06-20', type: 'Quiet Period' },
      { start: '2024-06-21', end: '2024-07-05', type: 'Dead Period' },
      { start: '2024-07-06', end: '2024-07-25', type: 'Evaluation Period' },
      { start: '2024-07-26', end: '2024-09-09', type: 'Quiet Period' },
      { start: '2024-09-10', end: '2024-10-05', type: 'Contact Period' },
    ],
    baseball: [
      { start: '2024-01-01', end: '2024-01-14', type: 'Contact Period' },
      { start: '2024-01-15', end: '2024-02-01', type: 'Dead Period' },
      { start: '2024-02-02', end: '2024-05-31', type: 'Evaluation Period' },
      { start: '2024-06-01', end: '2024-08-31', type: 'Dead Period (Draft/Post-Draft)' },
      { start: '2024-09-01', end: '2024-12-31', type: 'Contact Period' },
    ],
  }

  return periods[sport] ?? []
}

export function checkTransferEligibility(prospect: Prospect): {
  eligible: boolean
  reason: string
} {
  if (prospect.eligibilityRemaining === 0) {
    return {
      eligible: false,
      reason: 'No remaining eligibility years — prospect cannot transfer and compete',
    }
  }

  if (prospect.transferPortalStatus === 'committed') {
    return {
      eligible: false,
      reason: 'Prospect has already committed to another program via transfer portal',
    }
  }

  if (prospect.transferPortalStatus === 'withdrawn') {
    return {
      eligible: true,
      reason: 'Prospect withdrew from portal — may re-enter portal during open window',
    }
  }

  if (prospect.transferPortalStatus === 'entered') {
    return {
      eligible: true,
      reason: 'Prospect is actively in the transfer portal — immediate contact permitted',
    }
  }

  // One-time transfer rule under current NCAA rules
  if ((prospect.eligibilityRemaining ?? 1) >= 1) {
    return {
      eligible: true,
      reason: 'Eligible under NCAA one-time transfer rule — no waiver needed for D1 to D1 transfers',
    }
  }

  return {
    eligible: true,
    reason: 'Transfer eligibility status unclear — verify with compliance office',
  }
}

export function getScholarshipEquivalencies(sport: Sport, division: Division): number {
  const equivalencies: Record<Sport, Record<Division, number>> = {
    football: {
      D1: 85,
      D2: 36,
      D3: 0,
      NAIA: 24,
      JUCO: 85,
    },
    basketball: {
      D1: 13,
      D2: 10,
      D3: 0,
      NAIA: 11,
      JUCO: 15,
    },
    baseball: {
      D1: 11.7,
      D2: 9,
      D3: 0,
      NAIA: 12,
      JUCO: 24,
    },
  }

  return equivalencies[sport]?.[division] ?? 0
}

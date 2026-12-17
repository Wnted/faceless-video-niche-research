import { atom, read, update } from 'claude-code'
import type { Register, SessionRateLimit } from 'claude-code'

import type { Reading } from '../types'

const reading = atom({ plugin: 'usage-budget', key: 'reading' } as const, null)
const auto = atom({ plugin: 'usage-budget', key: 'auto' } as const, false)
const warned = atom({ plugin: 'usage-budget', key: 'warned' } as const, false)

/** Kept free for the person: this many % of weekly usage for every day left before the reset. */
const RESERVE_PER_DAY = 4
/** Automation also stops when the 5-hour window passes this. */
const SESSION_STOP = 90
/** Scheduled prompts start with this marker so the guard knows they are automation. */
const MARK = '[automation]'
const DAY = 86_400_000

function compute(limits: SessionRateLimit[], now: number): Reading {
  const five = limits.find(l => l.kind === 'five_hour')
  const week = limits.find(l => l.kind === 'seven_day')
  const resets = week?.resetsAt ? Date.parse(week.resetsAt) : NaN
  const daysLeft = Number.isFinite(resets) ? Math.max(1, Math.ceil((resets - now) / DAY)) : 7
  return {
    session: five?.percentUsed ?? null,
    week: week?.percentUsed ?? null,
    cap: Math.max(0, 100 - RESERVE_PER_DAY * daysLeft),
    daysLeft,
  }
}

function overBudget(r: Reading | null): string | undefined {
  if (!r) return undefined
  if (r.week !== null && r.week > r.cap)
    return `weekly usage is ${r.week}%, over the automation cap of ${r.cap}% (${RESERVE_PER_DAY}% per remaining day is kept for the person)`
  if (r.session !== null && r.session > SESSION_STOP)
    return `the 5-hour window is at ${r.session}%, over ${SESSION_STOP}%`
  return undefined
}

function line(r: Reading): string {
  const s = r.session === null ? '–' : `${r.session}%`
  const w = r.week === null ? '–' : `${r.week}%`
  return `Usage: session ${s} · week ${w} · automation cap ${r.cap}%`
}

export const register: Register = on => {
  on('session.measure', async ($, e, next) => {
    const r = compute(e.rateLimits, await $.clock.now())
    await update($, reading, () => r)
    $.ui.status(line(r))
    const why = overBudget(r)
    if (why && !(await read($, warned))) {
      await update($, warned, () => true)
      $.ui.toast(`Automation paused: ${why}.`)
    }
    if (!why) await update($, warned, () => false)
    return next(e)
  })

  on('prompt.submit', async ($, e, next) => {
    if (e.text.includes(MARK)) await update($, auto, () => true)
    return next(e)
  })

  on('tool.call', async ($, e, next) => {
    if (!(await read($, auto))) return next(e)
    const why = overBudget(await read($, reading))
    return why
      ? { deny: `usage-budget: ${why}. Stop now: make no more tool calls and reply in one line that this run was skipped to protect the person's usage.` }
      : next(e)
  }).catch(($, e, next) => (next.called ? next(e) : next(e)))

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const r = await read($, reading)
    if (e.props.hasSurvey || r === null || (r.session === null && r.week === null)) return next(e)
    const { Box, Text } = $.ui.resolve(e)
    const ht = e.surface === 'terminal' ? 1 : 0.3
    const track = e.surface === 'terminal' ? 'userMessageBackground' : 'promptBorder'
    const bar = (label: string, pct: number | null, color: string) => (
      <Box key={label} flexDirection="column" gap="xs" flexGrow={1}>
        <Text dimColor>
          {label}: {pct === null ? '–' : `${pct}%`}
        </Text>
        <Box backgroundColor={track} height={ht} width="100%">
          <Box backgroundColor={color} height={ht} width={`${Math.min(100, Math.round(pct ?? 0))}%`} />
        </Box>
      </Box>
    )
    const paused = overBudget(r) !== undefined
    return (
      <Box flexDirection="column" gap="xs">
        <Box gap="md">
          {bar('Session (5h)', r.session, (r.session ?? 0) > SESSION_STOP ? 'error' : 'success')}
          {bar('Week', r.week, paused ? 'warning' : 'success')}
        </Box>
        <Text dimColor>
          {paused ? 'Automation paused' : `Automation may use up to ${r.cap}%`} · {RESERVE_PER_DAY}% kept for you per day ({r.daysLeft}d to reset)
        </Text>
      </Box>
    )
  })
}

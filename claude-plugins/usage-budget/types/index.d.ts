export type Reading = {
  session: number | null
  week: number | null
  cap: number
  daysLeft: number
}

declare module 'claude-code' {
  interface PluginState {
    'usage-budget': { reading: Reading | null; auto: boolean; warned: boolean }
  }
}

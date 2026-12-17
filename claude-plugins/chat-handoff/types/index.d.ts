declare module 'claude-code' {
  interface PluginState {
    'chat-handoff': { tokens: number; isDue: boolean; isDismissed: boolean }
  }
}
export type HandoffState = { tokens: number; isDue: boolean; isDismissed: boolean }

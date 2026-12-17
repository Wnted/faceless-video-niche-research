import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'

const tokens = atom({ plugin: 'chat-handoff', key: 'tokens' } as const, 0)
const isDue = atom({ plugin: 'chat-handoff', key: 'isDue' } as const, false)
const isDismissed = atom({ plugin: 'chat-handoff', key: 'isDismissed' } as const, false)

/** Past this many tokens every turn re-reads a lot of history: time for a fresh chat. */
const DUE_AT = 120_000

const HANDOFF = `Write a handoff so a brand-new chat can continue this work exactly. Steps:
1. Write a note (max ~80 lines, plain markdown) with: Goal; Current state (what works, what is deployed/running); Key decisions and the person's preferences; Files and repos that matter (paths); Open problems and risks; Next steps in order; What the person still has to do; Exact text to paste into the new chat to resume.
2. Save it in the current git repository (if any) at docs/handoff/<YYYY-MM-DD-HHMM>-<short-slug>.md, point CLAUDE.md's "Latest handoff" line at it (add the line if missing), commit and push.
3. If an Obsidian vault repository is configured (run: /handoff-vault to see it), also copy the note into that repo at "Claude Handoffs/<same file name>", commit and push. If none is configured, say so in one line.
4. Reply with only: where the note was saved, and the one line to paste into a new chat.`

async function handoffText($: { store: { get: (k: string) => Promise<unknown> } }): Promise<string> {
  const vault = (await $.store.get('vault')) as string | undefined
  return HANDOFF + (vault ? `\nObsidian vault repository: ${vault}` : '\nNo Obsidian vault repository is configured.')
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'handoff', description: 'Write a handoff note (repo + Obsidian) so a new chat can continue this one' })
    await $.command.register({ name: 'handoff-vault', description: 'Show or set the Obsidian vault repo: /handoff-vault owner/repo' })
    return next(e)
  })

  on('command.run', { command: 'handoff' }, async ($, e) => {
    return { context: [await handoffText($)] }
  })

  on('command.run', { command: 'handoff-vault' }, async ($, e) => {
    const arg = e.args.trim()
    if (arg) {
      await $.store.set('vault', arg)
      return { text: `Handoffs will also be pushed to ${arg} (folder "Claude Handoffs").`, isTextDisplayOnly: true }
    }
    const vault = (await $.store.get('vault')) as string | undefined
    return { text: vault ? `Obsidian vault repo: ${vault}` : 'No vault set. Use /handoff-vault owner/repo', isTextDisplayOnly: true }
  })

  on('session.measure', async ($, e, next) => {
    const t = e.context.tokens ?? 0
    await update($, tokens, () => t)
    if (t >= DUE_AT && !(await read($, isDue))) {
      await update($, isDue, () => true)
      $.ui.toast(`This chat is ${Math.round(t / 1000)}k tokens. Time for a new one: run /handoff first.`)
    }
    return next(e)
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey || !(await read($, isDue)) || (await read($, isDismissed))) return next(e)
    const { Box, Button, Text } = $.ui.resolve(e)
    const k = Math.round((await read($, tokens)) / 1000)
    return (
      <Box gap="sm">
        <Text>This chat is {k}k tokens: write a handoff and start a new chat to save usage.</Text>
        <Button key="go" label="Write handoff" onPress={async () => $.prompt.submit({ text: await handoffText($) })} />
        <Button key="later" label="Later" onPress={() => update($, isDismissed, () => true)} />
      </Box>
    )
  })
}

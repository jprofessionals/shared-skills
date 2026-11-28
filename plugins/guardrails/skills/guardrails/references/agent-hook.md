# Agent hook

Step 8. agentic-dev's verification-at-scale guideline says to run the cheap
checks automatically when the agent stops, so a green result is not left to
memory. The hook runs `scripts/verify.sh --fast` and sends the agent back when
it fails. CI still runs the full verify.

## The script

Copy [agent-stop-hook.sh](../assets/agent-stop-hook.sh) to
`scripts/agent-stop-hook.sh` and keep it executable. It takes the client name
(`claude` or `codex`) and reads the hook's JSON on stdin. What it does:

- **Silent** when `scripts/verify.sh` is missing, or when `--fast` exits 64 (no
  fast mode).
- **Silent** when the working tree has no uncommitted changes, or when the fast
  checks pass. Either one clears the attempt count for the session. A turn
  without edits on a tree that is already dirty still runs the fast checks: if
  they fail, the agent's earlier work is broken and it is sent back to fix it.
- **Silent** when the attempt count cannot be saved, because the three-attempt
  limit would not hold.
- **Blocks the stop** on failures 1, 2 and 3 with
  `{"decision":"block","reason":"scripts/verify.sh --fast failed (attempt N of 3). ... Last output: <last line>"}`.
  The reason reaches the agent, which runs the checks and fixes the cause. The
  last line verify printed should name the failing check, so make
  `scripts/verify.sh` end its failure output with that name.
- **Stops blocking** from failure 4 on: the agent stops, and a `systemMessage`
  warns the human that the fast checks still fail. Both clients show
  `systemMessage` to the user, not to the agent. This follows agentic-dev's
  verification guideline: three attempts, then a human.
- Keeps the count in `.git/guardrails-hook/<session>.attempts`, outside the
  working tree. It always exits 0, so a broken hook cannot trap the agent.

## Wire it into the clients

Both formats were checked on 2026-11-25. If a client ignores the hook, look up
its current hook documentation before changing anything.

**Claude Code**, in the committed `.claude/settings.json`
([hooks reference](https://code.claude.com/docs/en/hooks)). Merge it into the
existing file; never overwrite other settings:

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "\"${CLAUDE_PROJECT_DIR}\"/scripts/agent-stop-hook.sh claude",
            "timeout": 120
          }
        ]
      }
    ]
  }
}
```

**Codex**, in the committed `.codex/hooks.json`
([hooks](https://developers.openai.com/codex/hooks), which currently redirects to
learn.chatgpt.com):

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "\"$(git rev-parse --show-toplevel)\"/scripts/agent-stop-hook.sh codex",
            "timeout": 120
          }
        ]
      }
    ]
  }
}
```

The timeout is in seconds. `scripts/verify.sh --fast` must finish well inside
it; measure it during the proof and say if it is close.

## Trust

Each developer trusts the hook once. The skill cannot do it for them, so list it
under "left for a human":

- **Claude Code:** project hooks run after the developer accepts the workspace
  trust dialog for the folder.
- **Codex:** the project must be trusted, and the hook itself is reviewed and
  trusted in `/hooks`. Codex stores the trust against the hook's hash, so a
  changed hook needs trusting again.

## Prove it

With one deliberate violation in place, end an agent turn: the hook must block
with "attempt 1 of 3". Remove the violation and end the turn again: the hook
stays silent. Record both in the agent hook row of `docs/guardrails.md`. If you
cannot end a real agent turn, pipe `{"session_id":"proof"}` into
`scripts/agent-stop-hook.sh claude` instead, and say so.

Every tool `--fast` needs must be installed, or every stop is blocked. Make
`scripts/verify.sh` say which tool is missing and how to get it.

## Don't

- **Don't** run the full verify in the hook. Bad: integration tests on every
  stop. Good: `--fast`, in seconds.
- **Don't** let the hook block forever. Bad: a hook that blocks until green. Good:
  three attempts, then a message telling the agent to ask a human.
- **Don't** overwrite the developer's settings file. Bad: writing a new
  `.claude/settings.json` over the existing one. Good: merge in the `Stop` entry.
- **Don't** claim the hook works before a turn has actually been blocked by it.

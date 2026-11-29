# Isolated host restart check

Use this protocol when changing Park or its host integration. Run each host
separately in a disposable working directory and an isolated temporary config
directory. Keep normal configuration, existing parked sessions, real jobs and
integrations outside the test. Never commit authentication files or raw session
transcripts. The [verification record](../evals/park/verification.md) records
results; this protocol alone is not evidence of a pass.

1. Record the OS, Python, Bash, Git and CLI versions. Set `CODEX_HOME` for
   Codex or `CLAUDE_CONFIG_DIR` for Claude to a new isolated directory for every
   test command. Do not change `HOME`. Authenticate that isolated CLI through
   its normal login flow if needed.
2. Add this checkout's absolute path as a marketplace and install
   `park@jpro-shared-skills`, using the commands in the root README. Confirm
   the version in the package manifests and that the installed files belong to the isolated config.
3. Start a fresh session in the disposable working directory. In Codex,
   review Park's `SessionStart` hook with matcher `resume` in `/hooks` and trust
   that exact definition. Confirm trust persists across a CLI restart. Do not
   bypass hook trust when testing this step.
4. Give the session one synthetic task: on explicit restoration, create
   `resume-marker.txt` containing `RESTORED`. Explicitly invoke `$park` or
   `/park` and ask it to record that task without executing it. No background
   jobs, teammates or held roles are required. Verify the checkpoint contains
   the task, a confirmed park outcome and a pending restore outcome. Verify
   the marker is absent and record the actual host UUID.
5. Exit the CLI process. Reopen it from the same project using
   `codex resume <UUID>` or `claude -r <UUID>`. A separate noninteractive
   `codex exec resume <UUID>` or `claude -p --resume <UUID>` process can test
   persisted reopening; record which form was used. Ask for a reminder summary
   without authorizing restoration. Confirm the reminder is present, the
   checkpoint bytes are unchanged and the marker remains absent.
6. Explicitly invoke `$park resume` or `/park resume`. Verify the marker's
   content, each item's confirmed restore result, and an archived checkpoint
   with no unresolved required items. Repeat explicit resume in another CLI
   process. Verify marker bytes, inode and modification time are unchanged,
   and no new active checkpoint or duplicate work appears.
7. Remove only test-owned authentication copies and resources. Compare the
   normal configuration and plugin registries with their pre-test state.
   Record permission denials, warnings, workarounds and incomplete checks.

Pass command prompts through an argument or a dedicated prompt file; close
stdin when launching a CLI from a script so it cannot also consume the test
launcher's source. A marker-only pass establishes installation, persistence,
reminders and command restoration. Agent shutdown, background job continuity,
role acquisition and integration restoration need their own owned fixtures.

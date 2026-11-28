# Park 0.4.0 public preview

Park settles a session on explicit invocation and restores its recorded work
on explicit request. The resume hook only reminds. Existing session names are
preserved; CLI reopening uses the recorded UUID or the host's session picker.

This preview adds capability-based agent handling, collision-safe project
identity, atomic recovery checkpoints before consequential actions, and
per-item restoration progress. Codex writes new checkpoints under its own
configuration directory while retaining validated legacy reads. Unresolved
work stays recoverable; journal updates and host actions do not provide
exactly-once execution.

See the [verification record](../../evals/park/verification.md) for executable
results, model-driven exercises and remaining host limitations. See the
[installation instructions](../../README.md#install-from-this-checkout) and
[security reporting policy](../../SECURITY.md).

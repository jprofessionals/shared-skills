"""Optional Agent Mail CLI adapter: context, release and acquire only."""
import json


def context(run, agent, cwd, project=None):
    command = ["agent-mail", "context", "--json", "--agent-id", agent]
    if project:
        command += ["--project", project]
    result = json.loads(run(command, cwd))
    if result.get("schema_version") != 1 or result.get("agent") != agent or not isinstance(result.get("roles"), list):
        raise ValueError("unsupported Agent Mail context schema or identity")
    return result


def observe(run, item, phase, agent, cwd):
    resource = item["resource"]
    expected = resource["agent"] if phase == "park" else agent
    result = context(run, expected, cwd, resource["project"])
    roles = [r for r in result["roles"] if r["role"] == resource["role"]]
    if len(roles) != 1:
        raise ValueError("Agent Mail role is missing or ambiguous")
    owner = roles[0]["owner"]
    if phase == "park":
        if owner is None:
            return "completed"
        if owner != resource["agent"] or expected != agent:
            raise ValueError("Agent Mail role belongs to another session")
        return "pending"
    if owner == agent:
        return "completed"
    if owner is not None:
        raise ValueError("Agent Mail role has another owner; no takeover attempted")
    return "pending"


def act(run, item, phase, agent, cwd):
    resource = item["resource"]
    run(["agent-mail", "role", "release" if phase == "park" else "acquire",
         resource["role"], "--project", resource["project"], "--agent-id", agent], cwd)

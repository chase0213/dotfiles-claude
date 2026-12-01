#!/usr/bin/env python3
"""Validate the tracked Claude Code configuration without third-party packages."""

from pathlib import Path
import json
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
WRITE_AGENTS = {"implementer", "test-writer"}
VALID_EFFORTS = {"low", "medium", "high", "xhigh", "max"}
KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def parse_frontmatter(path: Path) -> tuple[dict[str, object], str]:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"\A---\n(.*?)\n---(?:\n(.*)|\Z)", text, flags=re.DOTALL)
    if not match:
        fail(f"{path.relative_to(ROOT)}: missing or invalid YAML frontmatter")
    raw_meta = match.group(1)
    body = (match.group(2) or "").strip()

    fields: dict[str, object] = {}
    lines = raw_meta.splitlines()
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        if not line.strip() or line.lstrip().startswith("#"):
            idx += 1
            continue
        if ":" not in line or line[0].isspace():
            fail(f"{path.relative_to(ROOT)}: malformed frontmatter line: {line!r}")
        key, raw_value = line.split(":", 1)
        key = key.strip()
        value = raw_value.strip()

        if value in {">", ">-", "|", "|-"}:
            block_lines: list[str] = []
            idx += 1
            while idx < len(lines) and (lines[idx].startswith(" ") or lines[idx] == ""):
                block_lines.append(lines[idx].strip())
                idx += 1
            joiner = " " if value.startswith(">") else "\n"
            fields[key] = joiner.join(part for part in block_lines if part).strip()
            continue

        if value == "":
            items: list[str] = []
            idx += 1
            while idx < len(lines) and re.match(r"^\s*-\s+", lines[idx]):
                items.append(re.sub(r"^\s*-\s+", "", lines[idx]).strip().strip("\"'"))
                idx += 1
            fields[key] = items
            continue

        if value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            fields[key] = (
                [item.strip().strip("\"'") for item in inner.split(",") if item.strip()]
                if inner
                else []
            )
        elif value in {"true", "false"}:
            fields[key] = value == "true"
        elif value.isdigit():
            fields[key] = int(value)
        else:
            fields[key] = value.strip("\"'")
        idx += 1

    return fields, body


def parse_tool_list(value: object) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return []


def validate_instructions() -> None:
    claude_md = ROOT / "CLAUDE.md"
    if not claude_md.is_file() or not claude_md.read_text(encoding="utf-8").strip():
        fail("CLAUDE.md: missing or empty")


def validate_settings_template() -> None:
    settings_path = ROOT / "settings.example.json"
    if not settings_path.is_file():
        fail("settings.example.json: file is missing")
    try:
        data = json.loads(settings_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"settings.example.json: invalid JSON ({exc})")

    if not isinstance(data, dict):
        fail("settings.example.json: top-level value must be an object")

    for forbidden in ("feedbackSurveyState", "agentPushNotifEnabled", "skipWorkflowUsageWarning"):
        if forbidden in data:
            fail(f"settings.example.json: machine-local state key {forbidden!r} must not be in template")

    attribution = data.get("attribution")
    if attribution is not False:
        if not isinstance(attribution, dict) or attribution.get("commit") != "" or attribution.get("pr") != "":
            fail("settings.example.json: attribution should disable commit and pr trailers")

    permissions = data.get("permissions")
    if not isinstance(permissions, dict) or not isinstance(permissions.get("deny"), list) or not permissions["deny"]:
        fail("settings.example.json: permissions.deny should define baseline guardrails")


def validate_agents() -> set[str]:
    agent_paths = sorted((ROOT / "agents").glob("*.md"))
    if not agent_paths:
        fail("agents/: no custom agents found")

    agent_names: set[str] = set()
    for path in agent_paths:
        fields, body = parse_frontmatter(path)
        name = fields.get("name")
        description = fields.get("description")
        if not isinstance(name, str) or not KEBAB_RE.match(name):
            fail(f"{path.relative_to(ROOT)}: name must be lowercase kebab-case")
        if name != path.stem:
            fail(f"{path.relative_to(ROOT)}: name must match filename stem")
        if name in agent_names:
            fail(f"{path.relative_to(ROOT)}: duplicate agent name {name!r}")
        agent_names.add(name)

        if not isinstance(description, str) or not description.strip():
            fail(f"{path.relative_to(ROOT)}: non-empty description is required")

        if "model" in fields:
            fail(f"{path.relative_to(ROOT)}: omit model so subagents inherit the active session model")

        effort = fields.get("effort")
        if effort is not None and effort not in VALID_EFFORTS:
            fail(f"{path.relative_to(ROOT)}: invalid effort {effort!r}")

        if name not in WRITE_AGENTS:
            tools = set(parse_tool_list(fields.get("tools")))
            disallowed = set(parse_tool_list(fields.get("disallowedTools")))
            if not tools:
                fail(f"{path.relative_to(ROOT)}: reviewer must declare tools")
            if tools & {"Write", "Edit", "MultiEdit"}:
                fail(f"{path.relative_to(ROOT)}: reviewer must not grant Write/Edit tools")
            if not {"Write", "Edit"}.issubset(disallowed):
                fail(f"{path.relative_to(ROOT)}: reviewer should disallow Write and Edit")
            max_turns = fields.get("maxTurns")
            if not isinstance(max_turns, int) or max_turns < 1:
                fail(f"{path.relative_to(ROOT)}: reviewer must set positive integer maxTurns")

        if not body:
            fail(f"{path.relative_to(ROOT)}: prompt body is empty")

    return agent_names


def validate_skills() -> set[str]:
    if (ROOT / "commands").exists():
        fail("commands/: legacy commands directory should be migrated into skills/")

    skill_paths = sorted((ROOT / "skills").glob("*/SKILL.md"))
    if not skill_paths:
        fail("skills/: no skills found")

    skill_names: set[str] = set()
    for path in skill_paths:
        fields, body = parse_frontmatter(path)
        name = fields.get("name")
        description = fields.get("description")
        if not isinstance(name, str) or not KEBAB_RE.match(name):
            fail(f"{path.relative_to(ROOT)}: name must be lowercase kebab-case")
        if name != path.parent.name:
            fail(f"{path.relative_to(ROOT)}: name must match skill directory name")
        if name in skill_names:
            fail(f"{path.relative_to(ROOT)}: duplicate skill name {name!r}")
        skill_names.add(name)

        if not isinstance(description, str) or not description.strip():
            fail(f"{path.relative_to(ROOT)}: non-empty description is required")

        disable_auto = fields.get("disable-model-invocation")
        if disable_auto is not None and not isinstance(disable_auto, bool):
            fail(f"{path.relative_to(ROOT)}: disable-model-invocation must be boolean")

        if not body:
            fail(f"{path.relative_to(ROOT)}: skill body is empty")

    return skill_names


def main() -> None:
    validate_instructions()
    validate_settings_template()
    agent_names = validate_agents()
    skill_names = validate_skills()
    print(
        "Claude Code configuration is structurally valid "
        f"({len(agent_names)} agents, {len(skill_names)} skills)."
    )


if __name__ == "__main__":
    main()

#!/bin/sh
set -eu

usage() {
  printf '%s\n' "Usage: $0 [--force]"
  printf '%s\n' "  --force  back up conflicting managed CLAUDE, agent, and skill destinations before replacing them"
}

force=false
case "$#" in
  0) ;;
  1)
    case "$1" in
      --force) force=true ;;
      -h|--help) usage; exit 0 ;;
      *) usage >&2; exit 2 ;;
    esac
    ;;
  *) usage >&2; exit 2 ;;
esac

repo_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
config_dir="$HOME/.claude"
backup_suffix=".bak.$(date '+%Y%m%d-%H%M%S').$$"
conflicts=0

path_exists() {
  [ -e "$1" ] || [ -L "$1" ]
}

is_current_link() {
  [ -L "$2" ] && [ "$(readlink "$2")" = "$1" ]
}

require_file() {
  if [ ! -f "$1" ] || [ ! -r "$1" ]; then
    printf '%s\n' "Missing or unreadable source file: $1" >&2
    conflicts=$((conflicts + 1))
  fi
}

require_directory() {
  if [ ! -d "$1" ] || [ ! -r "$1" ]; then
    printf '%s\n' "Missing or unreadable source directory: $1" >&2
    conflicts=$((conflicts + 1))
  fi
}

preflight_parent() {
  if path_exists "$1" && [ ! -d "$1" ]; then
    printf '%s\n' "Required parent is not a directory: $1" >&2
    conflicts=$((conflicts + 1))
  fi
}

preflight_destination() {
  source_path=$1
  destination=$2

  if is_current_link "$source_path" "$destination"; then
    return
  fi
  if path_exists "$destination"; then
    if [ "$force" = false ]; then
      printf '%s\n' "Conflict: $destination" >&2
      conflicts=$((conflicts + 1))
    elif path_exists "${destination}${backup_suffix}"; then
      printf '%s\n' "Backup destination already exists: ${destination}${backup_suffix}" >&2
      conflicts=$((conflicts + 1))
    fi
  fi
}

preflight_parent "$config_dir"
preflight_parent "$config_dir/agents"
preflight_parent "$config_dir/skills"

require_file "$repo_dir/CLAUDE.md"
preflight_destination "$repo_dir/CLAUDE.md" "$config_dir/CLAUDE.md"

agent_count=0
for source_path in "$repo_dir"/agents/*.md; do
  [ -f "$source_path" ] || continue
  agent_count=$((agent_count + 1))
  require_file "$source_path"
  preflight_destination "$source_path" "$config_dir/agents/$(basename "$source_path")"
done
if [ "$agent_count" -eq 0 ]; then
  printf '%s\n' "No agent definitions found in $repo_dir/agents" >&2
  conflicts=$((conflicts + 1))
fi

skill_count=0
for source_path in "$repo_dir"/skills/*; do
  [ -d "$source_path" ] || continue
  skill_count=$((skill_count + 1))
  require_directory "$source_path"
  preflight_destination "$source_path" "$config_dir/skills/$(basename "$source_path")"
done
if [ "$skill_count" -eq 0 ]; then
  printf '%s\n' "No skills found in $repo_dir/skills" >&2
  conflicts=$((conflicts + 1))
fi

settings_destination="$config_dir/settings.json"
settings_action=keep
settings_source="$repo_dir/settings.example.json"
if [ -L "$settings_destination" ]; then
  if ! is_current_link "$repo_dir/settings.json" "$settings_destination"; then
    printf '%s\n' "Settings link is not managed by this repository: $settings_destination" >&2
    printf '%s\n' "Preserve its contents and replace it with a regular local file before retrying; --force does not replace settings links." >&2
    conflicts=$((conflicts + 1))
  elif [ ! -f "$settings_destination" ] || [ ! -r "$settings_destination" ]; then
    printf '%s\n' "Legacy settings link has no readable regular target: $settings_destination" >&2
    printf '%s\n' "Restore the old settings from backup before retrying. To explicitly start from defaults, move the broken link aside, then rerun." >&2
    conflicts=$((conflicts + 1))
  else
    settings_action=migrate
    settings_source="$settings_destination"
  fi
elif [ -e "$settings_destination" ]; then
  if [ ! -f "$settings_destination" ]; then
    printf '%s\n' "Settings destination is not a regular file: $settings_destination" >&2
    conflicts=$((conflicts + 1))
  fi
else
  settings_action=create
  if [ ! -f "$settings_source" ] || [ ! -r "$settings_source" ]; then
    printf '%s\n' "Missing or unreadable settings template: $settings_source" >&2
    conflicts=$((conflicts + 1))
  fi
fi

if [ "$conflicts" -gt 0 ]; then
  printf '%s\n' "Nothing was changed. Resolve the reported problems; --force only backs up CLAUDE, agent, and skill destinations." >&2
  exit 1
fi

mkdir -p "$config_dir/agents" "$config_dir/skills"

if [ "$settings_action" = keep ]; then
  printf '%s\n' "Kept machine-local settings: $settings_destination"
else
  settings_temp=$(mktemp "$config_dir/.settings.json.XXXXXX")
  trap 'rm -f "$settings_temp"' 0
  trap 'exit 1' 1 2 3 15
  cat "$settings_source" > "$settings_temp"
  chmod 600 "$settings_temp"
  if [ "$settings_action" = migrate ]; then
    settings_backup="${settings_destination}${backup_suffix}"
    mv "$settings_destination" "$settings_backup"
    if ! mv "$settings_temp" "$settings_destination"; then
      mv "$settings_backup" "$settings_destination"
      exit 1
    fi
    printf '%s\n' "Migrated legacy settings link to a local file; old link backed up at $settings_backup"
  else
    mv "$settings_temp" "$settings_destination"
    printf '%s\n' "Created machine-local settings from settings.example.json: $settings_destination"
  fi
  trap - 0 1 2 3 15
fi

link_path() {
  link_source=$1
  link_destination=$2

  if is_current_link "$link_source" "$link_destination"; then
    return
  fi

  link_backup=""
  if path_exists "$link_destination"; then
    link_backup="${link_destination}${backup_suffix}"
    mv "$link_destination" "$link_backup"
    printf '%s\n' "Backed up $link_destination -> $link_backup"
  fi

  if ! ln -s "$link_source" "$link_destination"; then
    if [ -n "$link_backup" ]; then
      mv "$link_backup" "$link_destination"
    fi
    exit 1
  fi
  printf '%s\n' "Linked $link_destination -> $link_source"
}

link_path "$repo_dir/CLAUDE.md" "$config_dir/CLAUDE.md"
for source_path in "$repo_dir"/agents/*.md; do
  [ -f "$source_path" ] || continue
  link_path "$source_path" "$config_dir/agents/$(basename "$source_path")"
done
for source_path in "$repo_dir"/skills/*; do
  [ -d "$source_path" ] || continue
  link_path "$source_path" "$config_dir/skills/$(basename "$source_path")"
done

legacy_command="$config_dir/commands/fix-github-issue.md"
if is_current_link "$repo_dir/commands/fix-github-issue.md" "$legacy_command"; then
  printf '%s\n' "Note: legacy command link still exists at $legacy_command; fix-github-issue is now a skill, so you may remove that old link."
fi

printf '%s\n' "Installed Claude Code configuration from $repo_dir"

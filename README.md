# dotfiles-claude

[Claude Code](https://claude.com/claude-code) のグローバル設定（`~/.claude/`）のうち、
公開しても問題のないファイルだけを抜き出して管理するリポジトリ。

## 構成

| パス | 内容 |
| --- | --- |
| `CLAUDE.md` | 全プロジェクトに適用されるグローバル指示書（ワークフロー / Git 方針） |
| `settings.json` | Claude Code 本体の設定（プラグイン有効化など） |
| `agents/` | 自作サブエージェント定義 |
| `commands/` | 自作スラッシュコマンド |
| `skills/` | 自作スキル |

## 使い方

このリポジトリの内容を `~/.claude/` 配下に配置すると有効になる。

### 方法 1: コピー

```sh
cp -r CLAUDE.md settings.json agents commands skills ~/.claude/
```

### 方法 2: シンボリックリンク（推奨）

このリポジトリを source-of-truth にしたい場合：

```sh
ln -sf "$PWD/CLAUDE.md"  ~/.claude/CLAUDE.md
ln -sf "$PWD/settings.json" ~/.claude/settings.json
ln -sf "$PWD/agents/implementer.md" ~/.claude/agents/implementer.md
ln -sf "$PWD/commands/fix-github-issue.md" ~/.claude/commands/fix-github-issue.md
ln -sf "$PWD/skills/feature-dev" ~/.claude/skills/feature-dev
```

## このリポジトリで管理しないもの

`~/.claude/` 配下には以下のような個人情報・ローカル状態が含まれるため、
リポジトリには含めない（`.gitignore` で明示的に除外）。

- `projects/` — 全プロジェクトの会話履歴 JSONL
- `history.jsonl` — プロンプト履歴
- `sessions/`, `plans/`, `tasks/` — 進行中作業の状態
- `settings.local.json` — ローカル固有の hook 設定
- `cache/`, `telemetry/`, `backups/`, `shell-snapshots/` 等 — キャッシュ・バックアップ
- `plugins/` — インストール済みプラグイン状態

# dotfiles-claude

[Claude Code](https://claude.com/claude-code) のグローバル設定（`~/.claude/`）のうち、
公開しても問題のないファイルだけを抜き出して管理するリポジトリ。

## 構成

| パス | 内容 |
| --- | --- |
| `CLAUDE.md` | 全プロジェクトに適用されるグローバル指示書（ワークフロー / Review / Git 方針） |
| `settings.json` | Claude Code 本体の設定（プラグイン有効化など） |
| `agents/` | 自作サブエージェント定義 |
| `commands/` | 自作スラッシュコマンド |
| `skills/` | 自作スキル |

### サブエージェント (`agents/`)

実装系:

| 名前 | 役割 | モデル |
| --- | --- | --- |
| `implementer` | 仕様と Acceptance criteria が確定したサブタスクの実装 | sonnet |
| `test-writer` | 仕様から normal / abnormal / boundary の失敗テストを先に書く | sonnet |

レビュー系（必須 — `/multi-review` で毎回実行）:

| 名前 | 役割 | モデル |
| --- | --- | --- |
| `security-reviewer` | OWASP系・秘匿情報・認可・入力検証 | sonnet |
| `performance-reviewer` | N+1・計算量・I/O・インデックス・再レンダー | sonnet |
| `domain-reviewer` | プロジェクト固有のドメイン規則・用語・レイヤリング | sonnet |
| `maintainability-reviewer` | 命名・複雑度・重複・抽象漏れ | sonnet |

レビュー系（任意 — diff が trigger pattern にマッチした時のみ起動）:

| 名前 | 起動条件 | モデル |
| --- | --- | --- |
| `dependency-reviewer` | `package.json` / `Cargo.toml` / `requirements*.txt` / `go.mod` / `Gemfile` / lockfile / `Dockerfile` などの変更 | sonnet |
| `migration-reviewer` | `migrations/` / `db/migrate/` / `prisma/migrations/` / `alembic/versions/` / `schema.{rb,prisma}` / migration `*.sql` | sonnet |
| `a11y-reviewer` | `*.tsx` / `*.jsx` / `*.vue` / `*.svelte` / `*.astro` / HTML / focus・contrast関連 CSS | sonnet |
| `api-contract-reviewer` | OpenAPI / Swagger / `*.proto` / `*.graphql` / 公開 API route / SDK | sonnet |

### スキル (`skills/`)

| 名前 | 役割 |
| --- | --- |
| `feature-dev` | 大きめ機能の開発ワークフロー（設計 → 分割 → 実装 → 統合） |
| `multi-review` | 必須4 reviewer + 任意4 reviewer (trigger 一致時) を **並列起動** し、重複排除・優先度付けして 1本のレポートに統合 |
| `red-team` | 攻撃者視点で具体的シナリオを列挙 → 実装に照らして verify。`security-reviewer` を補完（置き換えではない） |

#### マルチパースペクティブ・レビューの設計思想

- 各 reviewer は **独立コンテキスト** で動くため、メイン会話のトークンは
  各 reviewer の **短い構造化レポート** だけが消費される。
- `multi-review` は 1メッセージ内で N 個の Agent tool を発火させ **並列実行**
  する。直列にしないこと（時間も無駄、コンテキスト分離も損なわれる）。
- コスト最適化:
  - **必須** reviewer は毎回実行。
  - **任意** reviewer は orchestrator が `git diff --name-only` で
    trigger pattern を pre-filter してから起動するか決める
    （= 不要な model call を発生させない）。
  - 各 optional reviewer 自身も Trigger セクションで self-skip 可能
    （二重防御）。
- 各 reviewer は `(a) 何を見る (b) 何を見ない (c) 出力フォーマット` を
  テンプレ化し、synthesis 側のパースとトークン消費を抑える。
- モデル階層: reviewer = `sonnet` / 呼び出し元 (synthesis) = `opus`。

#### 新しい reviewer を追加するとき

[`docs/agent-style-guide.md`](docs/agent-style-guide.md) を参照。
frontmatter・本文構造・出力フォーマット・severity スケール・
mandatory/optional の追加手順を定義している。

## 使い方

このリポジトリの内容を `~/.claude/` 配下に配置すると有効になる。

### 方法 1: コピー

```sh
cp -r CLAUDE.md settings.json agents commands skills ~/.claude/
```

### 方法 2: シンボリックリンク（推奨）

このリポジトリを source-of-truth にしたい場合：

```sh
ln -sf "$PWD/CLAUDE.md"    ~/.claude/CLAUDE.md
ln -sf "$PWD/settings.json" ~/.claude/settings.json
for f in agents/*.md; do ln -sf "$PWD/$f" "$HOME/.claude/$f"; done
for f in commands/*.md; do ln -sf "$PWD/$f" "$HOME/.claude/$f"; done
for d in skills/*/; do ln -sf "$PWD/$d" "$HOME/.claude/$d"; done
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

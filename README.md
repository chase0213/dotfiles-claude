# dotfiles-claude

[Claude Code](https://claude.com/claude-code) のグローバル設定（`~/.claude/`）のうち、
公開しても問題のないファイルだけを抜き出して管理するリポジトリ。

## 構成

| パス | 配置先 | 内容 |
| --- | --- | --- |
| `CLAUDE.md` | `~/.claude/CLAUDE.md` | 全プロジェクトに適用されるグローバル指示書（ワークフロー / Review / Git 方針） |
| `settings.example.json` | 初回のみ `~/.claude/settings.json` へコピー | 公開可能な初期設定（`attribution` 無効化・`permissions.deny` ベースライン等）。実設定は端末ローカルで管理 |
| `agents/*.md` | `~/.claude/agents/` | 自作サブエージェント定義（10種） |
| `skills/*/SKILL.md` | `~/.claude/skills/` | 自作スキル（5種、旧 `commands/` を統合） |
| `install.sh` | 任意 | 競合を事前検査してからシンボリックリンクを作成（`settings.json` は通常ファイルとして作成・移行） |
| `scripts/verify.py` | 任意 | 設定テンプレート、agent 制約、skill frontmatter の構造検証 |
| `scripts/test_install.py` | 任意 | 一時ディレクトリでインストール・旧設定リンク移行を検証 |

### サブエージェント (`agents/`)

全サブエージェントは `model` を省略し、親セッションのモデルを継承します。レビュー系は `disallowedTools: Write, Edit` と `maxTurns: 15` を設定しています。

実装系:

| 名前 | 役割 |
| --- | --- |
| `implementer` | 仕様と Acceptance criteria が確定したサブタスクの実装 |
| `test-writer` | 仕様から normal / abnormal / boundary の失敗テストを先に書く |

レビュー系（変更の挙動・リスクに応じて選択）:

| 名前 | 役割 | effort |
| --- | --- | --- |
| `security-reviewer` | OWASP系・秘匿情報・認可・入力検証 | `high` |
| `performance-reviewer` | N+1・計算量・I/O・インデックス・再レンダー | 継承 |
| `domain-reviewer` | プロジェクト固有のドメイン規則・用語・レイヤリング | `high` |
| `maintainability-reviewer` | 命名・複雑度・重複・抽象漏れ | 継承 |

専門レビュー系（ファイル名に加え、実際の変更内容で選択）:

| 名前 | 起動条件 | effort |
| --- | --- | --- |
| `dependency-reviewer` | `package.json` / `Cargo.toml` / `requirements*.txt` / `go.mod` / `Gemfile` / lockfile / `Dockerfile` などの変更 | 継承 |
| `migration-reviewer` | `migrations/` / `db/migrate/` / `prisma/migrations/` / `alembic/versions/` / `schema.{rb,prisma}` / migration `*.sql` | `high` |
| `a11y-reviewer` | `*.tsx` / `*.jsx` / `*.vue` / `*.svelte` / `*.astro` / HTML / focus・contrast関連 CSS | 継承 |
| `api-contract-reviewer` | OpenAPI / Swagger / `*.proto` / `*.graphql` / 公開 API route / SDK | `high` |

### スキル (`skills/`)

| 名前 | 役割 | 起動制御 |
| --- | --- | --- |
| `feature-dev` | 大きめ機能の開発ワークフロー（Design → Implement → Integrate） | 自動・手動 |
| `multi-review` | 関係する観点を選び、必要な独立レビューを並列実行。指摘を証拠で確認して統合 | 自動・手動 |
| `red-team` | 信頼境界に沿った攻撃シナリオを検証。件数ノルマを設けず、security review と重複する指摘は統合 | 自動・手動 |
| `human-review` | レビュー資料の依頼時、または人間の判断を伴う引き渡し時に、意思決定の経緯を含む HTML を作成。通常の完了報告では不要 | 自動・手動 |
| `fix-github-issue` | GitHub Issue の分析・最小修正・テスト（commit / push / PR は明示依頼時のみ） | 手動のみ (`disable-model-invocation: true`) |

#### 運用方針

- 常設指示は基本方針に絞り、詳細は必要な skill だけ読みます。
- `feature-dev` は承認・委任・モデル切り替え・コミットを一律に要求しません。
- reviewer は固定人数ではなく、変更の挙動とリスクで選択します。独立して有用なレビューは並列実行します。
- 未コミット・未追跡の対象も含めて範囲を確定し、指摘と severity を証拠で確認して統合します。
- reviewer の追加時は [`docs/agent-style-guide.md`](docs/agent-style-guide.md) を参照してください。

#### Reviewability の方針

内部の思考過程を忠実に再生できるとはみなさず、人間が技術判断を検証できる証拠と経緯を残します。

- 非自明な作業では、開始時の問題・前提・完了条件と、方針を変えた重要な観測を簡潔に記録します。全コマンドの逐語的な作業日誌にはしません。
- `feature-dev` は、観測した証拠、変わった判断、次の方針を開発中のチェックポイントとして残します。
- `human-review` は、問題認識、調査結果、選択、試行、方針転換、到達点を重要な転換点に絞って時系列に再構成します。
- 同時点のメッセージ、コード差分、テスト結果、実行ログに基づく事実と、最終成果物から事後的に推定した説明を区別します。記録にない比較検討や失敗を創作しません。
- `multi-review` は説明を証拠そのものとは扱わず、重要な主張をコードや検証結果と照合します。

## 使い方

`CLAUDE.md`、`agents/`、`skills/` を `~/.claude/` へシンボリックリンクで配置します。
`~/.claude/settings.json` は Claude Code 本体が UI 状態（`feedbackSurveyState` 等）やプラグイン設定を書き込むため、シンボリックリンクにせず端末ローカルの通常ファイルとして管理します。

### 推奨: `install.sh`

最初に構造を検証します:

```sh
python3 scripts/verify.py
```

通常実行は全配置先を事前検査し、既存の通常ファイル、他のリンク、ディレクトリと競合した場合は何も変更せず終了します。`~/.claude/settings.json` が存在しない場合だけ `settings.example.json` から権限 `600` で作成し、旧版が作成したこのリポジトリの `settings.json` への読み取り可能なリンクは内容を保持した通常ファイルへ移行します:

```sh
./install.sh
```

既存の管理対象（`CLAUDE.md`, `agents/`, `skills/`）を日時付きの `.bak.*` へ退避し、このリポジトリへのリンクに置き換える場合だけ `--force` を指定してください。`--force` でも既存の通常ファイル `settings.json` や非ディレクトリ親パスは変更しません。

```sh
./install.sh --force
```

再実行は安全で、すでに正しいリンクになっている項目は変更しません。開発時の回帰テスト:

```sh
python3 scripts/verify.py
python3 scripts/test_install.py
```

### 旧設定リンクからの移行メモ

旧版では `~/.claude/settings.json -> <repo>/settings.json` および `~/.claude/commands/fix-github-issue.md` をリンクしていました。
1. `./install.sh` を実行すると、`~/.claude/settings.json` は現在の内容を保持したまま端末ローカルの通常ファイルへ移行されます（移行後に必要に応じて `attribution` や `permissions.deny` を `settings.example.json` から取り込んでください）。
2. 移行完了後、リポジトリから旧 `settings.json` の追跡を外す場合は `git rm --cached settings.json` を実行できます。
3. 旧 `~/.claude/commands/fix-github-issue.md` が残っている場合は、`skills/fix-github-issue` へ統合済みのため削除して構いません。

## このリポジトリで管理しないもの

`~/.claude/` 配下には以下のような個人情報・端末固有状態が含まれるため、
リポジトリには含めない（`.gitignore` で明示的に除外）。

- `settings.json` — 端末固有の UI 状態・プラグイン有効化状態（初回のみ `settings.example.json` から生成）
- `settings.local.json` — ローカル固有の許可・hook 設定
- `projects/` — 全プロジェクトの会話履歴 JSONL
- `history.jsonl` — プロンプト履歴
- `sessions/`, `plans/`, `tasks/` — 進行中作業の状態
- `cache/`, `telemetry/`, `backups/`, `shell-snapshots/` 等 — キャッシュ・バックアップ
- `plugins/` — インストール済みプラグイン状態

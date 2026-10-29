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
| `install.sh` | 競合を事前検査してから `~/.claude/` へシンボリックリンクを作成 |

### サブエージェント (`agents/`)

実装系:

| 名前 | 役割 | モデル |
| --- | --- | --- |
| `implementer` | 仕様と Acceptance criteria が確定したサブタスクの実装 | sonnet |
| `test-writer` | 仕様から normal / abnormal / boundary の失敗テストを先に書く | sonnet |

レビュー系（変更の挙動・リスクに応じて選択）:

| 名前 | 役割 | モデル |
| --- | --- | --- |
| `security-reviewer` | OWASP系・秘匿情報・認可・入力検証 | sonnet |
| `performance-reviewer` | N+1・計算量・I/O・インデックス・再レンダー | sonnet |
| `domain-reviewer` | プロジェクト固有のドメイン規則・用語・レイヤリング | sonnet |
| `maintainability-reviewer` | 命名・複雑度・重複・抽象漏れ | sonnet |

専門レビュー系（ファイル名に加え、実際の変更内容で選択）:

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
| `multi-review` | 関係する観点を選び、必要な独立レビューを並列実行。指摘を証拠で確認して統合 |
| `red-team` | 信頼境界に沿った攻撃シナリオを検証。件数ノルマを設けず、security review と重複する指摘は統合 |
| `human-review` | レビュー資料の依頼時、または人間の判断を伴う引き渡し時に、意思決定の経緯を含む HTML を作成。通常の完了報告では不要 |

#### 運用方針

- 常設指示は基本方針に絞り、詳細は必要な skill だけ読みます。
- `feature-dev` は承認・委任・モデル切り替え・コミットを一律に要求しません。
- reviewer は固定人数ではなく、変更の挙動とリスクで選択します。独立して有用なレビューは並列実行します。
- 未コミット・未追跡の対象も含めて範囲を確定し、指摘と severity を証拠で確認して統合します。
- 上表のモデルは既存 agent 定義の設定です。メインセッションのモデル切り替えは要求しません。
- reviewer の追加時は [`docs/agent-style-guide.md`](docs/agent-style-guide.md) を参照してください。

#### Reviewability の方針

内部の思考過程を忠実に再生できるとはみなさず、人間が技術判断を検証できる証拠と経緯を残します。

- 非自明な作業では、開始時の問題・前提・完了条件と、方針を変えた重要な観測を簡潔に記録します。全コマンドの逐語的な作業日誌にはしません。
- `feature-dev` は、観測した証拠、変わった判断、次の方針を開発中のチェックポイントとして残します。
- `human-review` は、問題認識、調査結果、選択、試行、方針転換、到達点を重要な転換点に絞って時系列に再構成します。
- 同時点のメッセージ、コード差分、テスト結果、実行ログに基づく事実と、最終成果物から事後的に推定した説明を区別します。記録にない比較検討や失敗を創作しません。
- `multi-review` は説明を証拠そのものとは扱わず、重要な主張をコードや検証結果と照合します。

## 使い方

このリポジトリの内容を `~/.claude/` 配下に配置すると有効になる。

### 推奨: `install.sh`

通常実行は全配置先を事前検査し、既存の通常ファイル、他のリンク、ディレクトリと競合した場合は何も変更せず終了します。

```sh
./install.sh
```

既存の管理対象を日時付きの `.bak.*` へ退避し、このリポジトリへのリンクに置き換える場合だけ `--force` を指定してください。`~/.claude` や `agents`、`commands`、`skills` 自体がディレクトリでない場合は、`--force` でも変更しません。

```sh
./install.sh --force
```

再実行は安全で、すでに正しいリンクになっている項目は変更しません。開発時の回帰テスト:

```sh
python3 scripts/test_install.py
```

### 方法 1: コピー

```sh
cp -r CLAUDE.md settings.json agents commands skills ~/.claude/
```

### 方法 2: 手動シンボリックリンク

`install.sh` を使わず、このリポジトリを source of truth にしたい場合の初回配置例です。同名の配置先がある場合は上書きせず失敗するため、内容を確認して退避または統合してください。

```sh
mkdir -p "$HOME/.claude/agents" "$HOME/.claude/commands" "$HOME/.claude/skills"
ln -s "$PWD/CLAUDE.md" "$HOME/.claude/CLAUDE.md"
ln -s "$PWD/settings.json" "$HOME/.claude/settings.json"
for f in agents/*.md; do ln -s "$PWD/$f" "$HOME/.claude/agents/$(basename "$f")"; done
for f in commands/*.md; do ln -s "$PWD/$f" "$HOME/.claude/commands/$(basename "$f")"; done
for d in skills/*; do ln -s "$PWD/$d" "$HOME/.claude/skills/$(basename "$d")"; done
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

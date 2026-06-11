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

| 名前 | 役割 | モデル |
| --- | --- | --- |
| `implementer` | 仕様と Acceptance criteria が確定したサブタスクの実装 | sonnet |
| `test-writer` | 仕様から normal / abnormal / boundary の失敗テストを先に書く | sonnet |
| `security-reviewer` | OWASP系・秘匿情報・認可・入力検証などセキュリティ観点のレビュー | sonnet |
| `performance-reviewer` | N+1・計算量・I/O・インデックス等のパフォーマンス回帰のレビュー | sonnet |
| `domain-reviewer` | プロジェクト固有のドメイン規則・用語・レイヤリング違反のレビュー | sonnet |
| `maintainability-reviewer` | 命名・複雑度・重複・抽象漏れなど保守性のレビュー | sonnet |

### スキル (`skills/`)

| 名前 | 役割 |
| --- | --- |
| `feature-dev` | 大きめ機能の開発ワークフロー（設計 → 分割 → 実装 → 統合） |
| `multi-review` | 4つの reviewer を **並列起動** し、重複排除・優先度付けして 1本のレポートに統合 |

#### マルチパースペクティブ・レビューの設計思想

- 各 reviewer は **独立コンテキスト** で動くため、メイン会話のトークンは
  各 reviewer の **短い構造化レポート** だけが消費される。
- `multi-review` は 1メッセージ内で 4つの Agent tool を発火させ **並列実行**
  する。直列にしないこと（時間も無駄、コンテキスト分離も損なわれる）。
- 各 reviewer は `(a) 何を見る (b) 何を見ない (c) 出力フォーマット` を
  テンプレ化することで、synthesis 側のパースとトークン消費を抑える。
- モデルは reviewer = `sonnet` / 呼び出し元 (synthesis) = `opus` の階層。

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

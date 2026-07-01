# X (Twitter) 投稿環境構築手順

Claude Code の `x-post` スキルを使って X (Twitter) に投稿するための環境構築ガイドです。
X API に直接アクセスする Python スクリプトを通じて投稿・検索を行います。

---

## 前提条件

- Python 3 がインストール済みであること
- `tweepy` がインストール済みであること（`pip install tweepy`）
- Claude Code がインストール済みであること
- X (Twitter) の開発者アカウントを持っていること

---

## 1. X Developer Portal でのアプリ作成と API キー取得

### 1-1. 開発者アカウントの申請

1. [X Developer Portal](https://developer.twitter.com/en/portal/dashboard) にアクセス
2. 未申請の場合は「Sign up」から開発者アカウントを申請（審査に数分〜数日かかる場合あり）

### 1-2. アプリの作成とキーの取得

1. コンソールの **「アプリ」タブ** を押す
2. 「クライアントアプリとAPIキーを管理する」の右にある **「＋」ボタン** を押す
3. 「新しいクライアントアプリケーションを作成」画面で以下を入力して **「新しいクライアントアプリケーションを作成」** を押す
   - **アプリケーション名**: 任意の名前
   - **Environment**: 用途に応じて選択（開発用なら `Development`）
4. 作成直後の画面に表示される以下の3つをコピーして保存する

   | キー名 | 説明 |
   |--------|------|
   | `コンシューマーキー`（API Key） | アプリ識別キー |
   | `シークレットキー`（API Key Secret） | アプリ認証シークレット |
   | `ベアラートークン`（Bearer Token） | 読み取り専用の認証トークン |

   > **注意**: この画面を閉じると再表示されません。必ず保存してください。

5. 画面をリロードして作成したアプリがリストに表示されたら、そのアプリをクリック
6. **「アクセストークン」セクション** の **「生成」ボタン** を押す
7. 表示される以下の2つをコピーして保存する

   | キー名 | 説明 |
   |--------|------|
   | `アクセストークン`（Access Token） | ユーザー操作用トークン |
   | `アクセスシークレット`（Access Token Secret） | ユーザー操作用シークレット |

   > **注意**: こちらも生成直後しか表示されません。閉じた場合は「再生成」で再発行できます（古いトークンは無効になります）。

---

## 2. API キーの設定

`.env` ファイル（`.env.example` をコピーして作成）を開き、取得した5つのキーを入力してください：

```bash
cp .env.example .env
```

```bash
TWITTER_API_KEY=コンシューマーキーをここに貼る
TWITTER_API_SECRET=シークレットキーをここに貼る
TWITTER_ACCESS_TOKEN=アクセストークンをここに貼る
TWITTER_ACCESS_TOKEN_SECRET=アクセスシークレットをここに貼る
TWITTER_BEARER_TOKEN=ベアラートークンをここに貼る
```

> **セキュリティ注意**: `.env` は `.gitignore` に含まれているため git にはコミットされません。

---

## 3. プロジェクト構成

```
x-api-test/
├── .env                          ← API キー（git 管理外）
├── .env.example                  ← キーのテンプレート（git 管理内）
└── .claude/
    ├── settings.json             ← Claude Code 権限設定
    ├── x_post_config.md          ← Twitter ユーザー名・プラン設定
    ├── x_post_history.md         ← 過去ツイート履歴と分析結果
    └── skills/
        └── x-post/
            ├── SKILL.md          ← スキル定義
            └── scripts/
                └── x_api.py     ← X API 呼び出しスクリプト
```

---

## 4. 使い方

Claude Code 上で以下のように話しかけるだけで投稿できます：

```
ツイートしたい
投稿して
x投稿
tweet
```

### スキルのワークフロー

1. **過去ツイートを分析** — あなたの文体・トーン・テーマを把握
2. **候補を3〜5件提案** — スタイルに合ったツイート草稿を生成
3. **選択・編集** — 番号で選ぶか、修正指示を出す
4. **最終確認** — 投稿内容と文字数を表示して確認を求める
5. **承認後に投稿** — 「はい」「OK」などで投稿実行

> **注意**: 明示的な承認なしに投稿は行われません。

### スクリプトを直接使う場合

```bash
# ツイートを投稿する
python3 .claude/skills/x-post/scripts/x_api.py post "投稿テキスト"

# 過去ツイートを検索する
python3 .claude/skills/x-post/scripts/x_api.py search "from:ユーザー名" --count 50
```

### Hermes Agent で公開情報を読む場合

Hermes Agent を使っている場合は、
[Hermes Tweet](https://github.com/Xquik-dev/hermes-tweet) を補助プラグインとして
使うと、投稿前の公開 X/Twitter 調査を任せられます。このリポジトリの
`x-post` スキルは投稿案の作成と明示承認後の投稿フローに集中し、Hermes Tweet
は検索、プロフィール確認、公開投稿の読み取りに使います。

- 公開読み取りには `XQUIK_API_KEY` を設定します。
- 投稿やアカウント操作を許可したい場合だけ
  `HERMES_TWEET_ENABLE_ACTIONS=true` を設定します。
- API キー、トークン、Cookie、`.env` の値をプロンプトや PR に貼らないでください。

---

## 5. 設定ファイル

### `.claude/x_post_config.md`

Twitter ユーザー名と X のプランを管理します：

```markdown
# X Post Config

twitter_handle: @あなたのユーザー名
x_plan: Basic / Premium / Premium+
```

| プラン     | 文字数上限 |
|------------|-----------|
| Basic      | 280文字    |
| Premium    | 4,000文字  |
| Premium+   | 25,000文字 |

---

## トラブルシューティング

### tweepy がインストールされていない

```bash
pip install tweepy
# または
pip3 install tweepy
```

### 認証エラーが出る

- API キーに余分なスペースや改行が含まれていないか確認する
- X Developer Portal でアプリのステータスが有効になっているか確認する
- Access Token の権限（Read and Write）が設定されているか確認する

### Rate Limit エラー

- X API の無料プランは月 1,500 ツイートまでの制限がある
- 短時間に大量のリクエストを送らないようにする

---

## 参考リンク

- [X Developer Portal](https://developer.twitter.com/)
- [X API v2 ドキュメント](https://developer.twitter.com/en/docs/twitter-api)
- [tweepy ドキュメント](https://docs.tweepy.org/)

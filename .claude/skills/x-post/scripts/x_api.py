#!/usr/bin/env python3
"""X (Twitter) API client for Claude Code skill.

認証情報はプロジェクトルートの .env ファイルから読み込みます:
  TWITTER_API_KEY              — API Key (Consumer Key)
  TWITTER_API_SECRET           — API Key Secret (Consumer Secret)
  TWITTER_ACCESS_TOKEN         — Access Token
  TWITTER_ACCESS_TOKEN_SECRET  — Access Token Secret
  TWITTER_BEARER_TOKEN         — Bearer Token (検索用)
"""

import sys
import json
import os
import shutil
import argparse
from datetime import datetime


def load_dotenv():
    """.env ファイルを探して環境変数に読み込む。

    探索順:
      1. カレントディレクトリの .env（プロジェクトルートから実行された場合）
      2. このスクリプトから3階層上の .env（.claude/skills/x-post/ 基準）
    """
    candidates = [
        os.path.join(os.getcwd(), ".env"),
        os.path.join(os.path.dirname(__file__), "..", "..", "..", ".env"),
    ]
    for path in candidates:
        path = os.path.normpath(path)
        if os.path.exists(path):
            with open(path) as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        key, _, val = line.partition("=")
                        os.environ.setdefault(key.strip(), val.strip())
            return


def get_project_root() -> str:
    """プロジェクトルートディレクトリを返す。"""
    candidates = [
        os.getcwd(),
        os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "..")),
    ]
    for candidate in candidates:
        if os.path.exists(os.path.join(candidate, ".env")) or os.path.exists(os.path.join(candidate, ".claude")):
            return candidate
    return candidates[0]


def get_client():
    try:
        import tweepy
    except ImportError:
        print("Error: tweepy がインストールされていません。以下を実行してください:", file=sys.stderr)
        print("  pip install tweepy", file=sys.stderr)
        sys.exit(1)

    load_dotenv()

    required = ("TWITTER_API_KEY", "TWITTER_API_SECRET", "TWITTER_ACCESS_TOKEN", "TWITTER_ACCESS_TOKEN_SECRET")
    missing = [v for v in required if not os.environ.get(v)]
    if missing:
        print(f"Error: 以下の環境変数が未設定です: {', '.join(missing)}", file=sys.stderr)
        print("プロジェクトルートの .env に設定してください。", file=sys.stderr)
        sys.exit(1)

    return tweepy.Client(
        bearer_token=os.environ.get("TWITTER_BEARER_TOKEN"),
        consumer_key=os.environ["TWITTER_API_KEY"],
        consumer_secret=os.environ["TWITTER_API_SECRET"],
        access_token=os.environ["TWITTER_ACCESS_TOKEN"],
        access_token_secret=os.environ["TWITTER_ACCESS_TOKEN_SECRET"],
    )


def get_api_v1():
    """メディアアップロード用の tweepy.API (v1.1) を返す。"""
    try:
        import tweepy
    except ImportError:
        print("Error: tweepy がインストールされていません。pip install tweepy を実行してください。", file=sys.stderr)
        sys.exit(1)

    load_dotenv()

    auth = tweepy.OAuth1UserHandler(
        consumer_key=os.environ["TWITTER_API_KEY"],
        consumer_secret=os.environ["TWITTER_API_SECRET"],
        access_token=os.environ["TWITTER_ACCESS_TOKEN"],
        access_token_secret=os.environ["TWITTER_ACCESS_TOKEN_SECRET"],
    )
    return tweepy.API(auth)


def save_post_archive(text: str, tweet_id: str, image_paths: list[str] | None = None) -> str:
    """投稿内容と画像をアーカイブフォルダに保存する。

    保存先: .claude/posts/YYYYMMDD_HHMMSS_<tweet_id>/
      - post.md   — 投稿テキスト・URL・タイムスタンプ
      - image_1.* など — 添付画像のコピー
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    project_root = get_project_root()
    archive_dir = os.path.join(project_root, ".claude", "posts", f"{timestamp}_{tweet_id}")
    os.makedirs(archive_dir, exist_ok=True)

    url = f"https://x.com/i/web/status/{tweet_id}"
    post_md_lines = [
        "# 投稿アーカイブ",
        "",
        f"- **投稿日時**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **URL**: {url}",
        f"- **Tweet ID**: {tweet_id}",
        "",
        "## 投稿テキスト",
        "",
        text,
    ]

    if image_paths:
        post_md_lines += ["", "## 添付画像"]
        for i, src in enumerate(image_paths, 1):
            ext = os.path.splitext(src)[1]
            dest_name = f"image_{i}{ext}"
            dest_path = os.path.join(archive_dir, dest_name)
            shutil.copy2(src, dest_path)
            post_md_lines.append(f"- {dest_name}")

    with open(os.path.join(archive_dir, "post.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(post_md_lines) + "\n")

    return archive_dir


def post_tweet(text: str, image_paths: list[str] | None = None) -> None:
    client = get_client()

    media_ids = None
    if image_paths:
        if len(image_paths) > 4:
            print("Error: 添付できる画像は最大4枚です。", file=sys.stderr)
            sys.exit(1)
        api_v1 = get_api_v1()
        media_ids = []
        for path in image_paths:
            if not os.path.exists(path):
                print(f"Error: 画像ファイルが見つかりません: {path}", file=sys.stderr)
                sys.exit(1)
            media = api_v1.media_upload(filename=path)
            media_ids.append(media.media_id)

    kwargs = {"text": text}
    if media_ids:
        kwargs["media_ids"] = media_ids

    response = client.create_tweet(**kwargs)
    tweet_id = response.data["id"]

    archive_dir = save_post_archive(text, tweet_id, image_paths)

    result = {
        "id": tweet_id,
        "url": f"https://x.com/i/web/status/{tweet_id}",
        "archive": archive_dir,
    }
    print(json.dumps(result, ensure_ascii=False))


def search_tweets(query: str, count: int = 10) -> None:
    load_dotenv()
    try:
        import tweepy
    except ImportError:
        print("Error: tweepy がインストールされていません。pip install tweepy を実行してください。", file=sys.stderr)
        sys.exit(1)

    bearer = os.environ.get("TWITTER_BEARER_TOKEN")
    if not bearer:
        print("Error: TWITTER_BEARER_TOKEN が未設定です。検索には Bearer Token が必要です。", file=sys.stderr)
        sys.exit(1)

    client = tweepy.Client(bearer_token=bearer)
    max_results = max(10, min(count, 100))
    response = client.search_recent_tweets(
        query=query,
        max_results=max_results,
        tweet_fields=["created_at", "text", "author_id"],
    )

    tweets = []
    if response.data:
        for tweet in response.data:
            tweets.append({
                "id": str(tweet.id),
                "text": tweet.text,
                "created_at": str(tweet.created_at) if tweet.created_at else None,
            })

    print(json.dumps(tweets, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser(description="X (Twitter) API クライアント")
    sub = parser.add_subparsers(dest="cmd", required=True)

    post_p = sub.add_parser("post", help="ツイートを投稿する")
    post_p.add_argument("text", help="投稿するテキスト")
    post_p.add_argument(
        "--images",
        nargs="+",
        metavar="PATH",
        help="添付する画像ファイルのパス（最大4枚）",
    )

    search_p = sub.add_parser("search", help="ツイートを検索する")
    search_p.add_argument("query", help="検索クエリ（例: from:username）")
    search_p.add_argument("--count", type=int, default=10, help="取得件数（デフォルト: 10、最大: 100）")

    args = parser.parse_args()

    if args.cmd == "post":
        post_tweet(args.text, args.images)
    elif args.cmd == "search":
        search_tweets(args.query, args.count)


if __name__ == "__main__":
    main()

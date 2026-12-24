#!/usr/bin/env python3
"""今年の経過率 bot

年の経過 %（JST・切り捨て）が増えたときだけ、バーの画像つきで
Buffer 経由で X に投稿する。

使い方:
  python post.py check    API キーとチャンネルの確認だけ（投稿しない）
  python post.py dry-run  % の計算と画像生成だけ（投稿も git 操作もしない）
  python post.py run      本番: 画像を commit → Buffer へ投稿 → 状態を commit

環境変数:
  BUFFER_API_KEY  Buffer の API キー（check / run で必要）
"""

import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
API_URL = "https://api.buffer.com"
REPO_RAW = "https://raw.githubusercontent.com/nidoneru/year-progress-bot"
STATE_FILE = "state.json"
FONT_FILE = "ShipporiMincho-Bold.ttf"

CREATE_POST = """
mutation CreatePost($input: CreatePostInput!) {
  createPost(input: $input) {
    ... on PostActionSuccess { post { id status } }
    ... on MutationError { message }
  }
}
"""

CHANNELS_QUERY = """
query Channels($organizationId: OrganizationId!) {
  channels(input: { organizationId: $organizationId }) { id service }
}
"""


def now_jst():
    return datetime.now(JST)


def progress_percent(now):
    # 日数ベース: その日が年の何日目かで計算する（日付が変わると切り替わる）
    start = datetime(now.year, 1, 1, tzinfo=JST)
    end = datetime(now.year + 1, 1, 1, tzinfo=JST)
    days_total = (end - start).days
    day_of_year = (now.date() - start.date()).days + 1
    return day_of_year * 100 // days_total


def post_text(now, pct):
    # 残り日数は今日を含まない（明日〜12月31日まで）。12月31日は残り0日。
    start = datetime(now.year, 1, 1, tzinfo=JST)
    end = datetime(now.year + 1, 1, 1, tzinfo=JST)
    days_total = (end - start).days
    day_of_year = (now.date() - start.date()).days + 1
    remaining = days_total - day_of_year
    if pct == 0:
        return f"{now.year}年が始まりました\n残り{remaining}日です"
    if pct == 100:
        return f"{now.year}年の最終日です\n良いお年を！"
    return f"{now.year}年は {pct}% 経過\n残り{remaining}日です"


def load_state(year):
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            state = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        state = {}
    if state.get("year") != year:
        state = {"year": year, "last_posted_percent": -1}
    return state


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
        f.write("\n")


def gql(query, variables=None):
    key = os.environ.get("BUFFER_API_KEY")
    if not key:
        raise SystemExit("BUFFER_API_KEY is not set")
    body = json.dumps({"query": query, "variables": variables or {}}).encode()
    req = urllib.request.Request(
        API_URL,
        data=body,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as res:
        data = json.loads(res.read())
    if data.get("errors"):
        raise SystemExit(f"Buffer API error: {data['errors']}")
    return data["data"]


def list_channels():
    orgs = gql("{ account { organizations { id name } } }")["account"][
        "organizations"
    ]
    result = []
    for org in orgs:
        channels = gql(CHANNELS_QUERY, {"organizationId": org["id"]})["channels"]
        for ch in channels:
            result.append(
                {"organization": org["name"], "id": ch["id"], "service": ch["service"]}
            )
    return result


def find_x_channel():
    channels = list_channels()
    for ch in channels:
        if ch["service"] in ("twitter", "x"):
            return ch
    if len(channels) == 1:
        return channels[0]
    return None


def make_image(now, pct, path):
    from PIL import Image, ImageDraw, ImageFont

    year = now.year

    width, height = 1600, 900
    bg = (34, 34, 104)
    track = (25, 18, 75)
    green = (40, 181, 84)
    white = (255, 255, 255)
    im = Image.new("RGB", (width, height), bg)
    d = ImageDraw.Draw(im)
    font_year = ImageFont.truetype(FONT_FILE, 100)
    font_pct = ImageFont.truetype(FONT_FILE, 250)
    weekday = "月火水木金土日"[now.weekday()]
    date_text = f"令和{year - 2018}年{now.month}月{now.day}日（{weekday}）"
    d.text((width // 2, 110), date_text, font=font_year, fill=white, anchor="ma")
    bx0, bx1, by0, by1 = 200, 1400, 390, 480
    radius = (by1 - by0) // 2
    d.rounded_rectangle((bx0, by0, bx1, by1), radius=radius, fill=track)
    fill_w = int((bx1 - bx0) * pct / 100)
    if fill_w > 0:
        fill_w = max(fill_w, by1 - by0)
        d.rounded_rectangle(
            (bx0, by0, bx0 + fill_w, by1), radius=radius, fill=green
        )
    d.text((width // 2, 545), f"{pct}%", font=font_pct, fill=white, anchor="ma")
    im.save(path)


def git(*args):
    subprocess.run(["git", *args], check=True)


def commit_push(paths, message):
    git("add", *paths)
    if subprocess.run(["git", "diff", "--cached", "--quiet"]).returncode == 0:
        return False
    git("commit", "-m", message)
    git("push")
    return True


def cmd_check():
    channels = list_channels()
    print(f"channels: {len(channels)}")
    for ch in channels:
        print(f"  {ch['service']}  {ch['id']}  ({ch['organization']})")
    x = find_x_channel()
    print("X channel:", x["id"] if x else "NOT FOUND")


def cmd_dry_run():
    now = now_jst()
    pct = progress_percent(now)
    state = load_state(now.year)
    print(f"now: {now.isoformat()}")
    print(f"progress: {pct}%  last posted: {state['last_posted_percent']}%")
    path = f"images/bar-{now.year}-{pct:03d}.png"
    os.makedirs("images", exist_ok=True)
    make_image(now, pct, path)
    print(f"image: {path}")
    print(f"text: {post_text(now, pct)}")


def cmd_run():
    now = now_jst()
    pct = progress_percent(now)
    state = load_state(now.year)
    if pct <= state["last_posted_percent"]:
        print(
            f"no change: {pct}% (last posted {state['last_posted_percent']}%)"
        )
        return
    img = f"images/bar-{now.year}-{pct:03d}.png"
    os.makedirs("images", exist_ok=True)
    make_image(now, pct, img)
    commit_push([img], f"バー画像を追加（{now.year}年 {pct}%）")
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip()
    image_url = f"{REPO_RAW}/{sha}/{img}"
    channel = find_x_channel()
    if not channel:
        raise SystemExit("X channel not found in Buffer")
    text = post_text(now, pct)
    result = gql(
        CREATE_POST,
        {
            "input": {
                "channelId": channel["id"],
                "text": text,
                "schedulingType": "automatic",
                "mode": "shareNow",
                "assets": [{"image": {"url": image_url}}],
                # AI生成ラベル（2026-12-23決定。自動投稿のため）
                "metadata": {"twitter": {"isAiGenerated": True}},
            }
        },
    )["createPost"]
    post = result.get("post")
    if not post:
        raise SystemExit(f"createPost failed: {result}")
    print(f"posted: {post} text={text!r} image={image_url}")
    state["last_posted_percent"] = pct
    state["last_posted_at"] = now.isoformat()
    save_state(state)
    commit_push([STATE_FILE], f"投稿済みを{pct}%に更新")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "run"
    if mode == "check":
        cmd_check()
    elif mode == "dry-run":
        cmd_dry_run()
    elif mode == "run":
        cmd_run()
    else:
        raise SystemExit(f"unknown mode: {mode}")


if __name__ == "__main__":
    main()

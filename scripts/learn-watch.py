#!/usr/bin/env python3
"""扫描 LEARNED.md 的活跃仓库，把上游有新提交的仓库写进「需学习」章节。

用法：
    python scripts/learn-watch.py            # 只打印报告（默认，不改文件）
    python scripts/learn-watch.py --write    # 回写 LEARNED.md 的「需学习」章节

零第三方依赖，只用标准库。GitHub API 匿名调用限额 60 次/小时；
CI 里用 GITHUB_TOKEN 时限额为 5000 次/小时。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

MARKER_START = "<!-- learn-watch:start -->"
MARKER_END = "<!-- learn-watch:end -->"

# 学到的 commit 在「学到版本/commit」列里的形态：ded1337、cfc2b186、
# 09487b2（…）、v0.3.190（…）等；纯 tag / 分支名无法比较时跳过。
COMMIT_RE = re.compile("\b([0-9a-f]{7,40})\b")
# 表行：| [name](url) | 首次学习 | 最后跟进 | 学到版本/commit | 项目介绍 |
ROW_RE = re.compile(r'^\|\s*\[([^\]]+)\]\((https://github\.com/[^)\s]+)\)\s*\|\s*([^|]*)\|\s*([^|]*)\|\s*([^|]*)\|')


def api_get(url: str, token: str | None = None) -> object:
    req = urllib.request.Request(url, headers={"User-Agent": "learn-watch"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def parse_active_rows(text: str) -> list[dict]:
    """解析「学习登记表」里的活跃仓库行（跳过非活跃来源表）。"""
    rows: list[dict] = []
    in_active = False
    for line in text.splitlines():
        if line.startswith("## "):
            in_active = line.strip() == "## 学习登记表"
            continue
        if not in_active:
            continue
        m = ROW_RE.match(line)
        if not m:
            continue
        name, url, learned, last, ver = m.groups()
        if not url.startswith("https://github.com/"):
            continue
        rows.append(
            {
                "name": name.strip(),
                "url": url.strip(),
                "learned": learned.strip(),
                "last": last.strip(),
                "version": ver.strip(),
            }
        )
    return rows


def repo_slug(url: str) -> str:
    path = url.split("github.com/", 1)[1].rstrip("/")
    parts = path.split("/")
    return "/".join(parts[:2])


def check_row(row: dict, token: str | None) -> dict:
    """返回 {name,url,slug,status,ahead,head_sha,head_date,learned_sha}。"""
    slug = repo_slug(row["url"])
    info = {
        "name": row["name"],
        "url": row["url"],
        "slug": slug,
        "status": "unknown",
        "ahead": None,
        "head_sha": "",
        "head_date": "",
        "learned_sha": "",
    }
    try:
        repo = api_get(f"https://api.github.com/repos/{slug}", token)
    except (urllib.error.HTTPError, urllib.error.URLError, OSError) as exc:
        info["status"] = f"error: {exc}"
        return info
    branch = repo.get("default_branch", "main")
    info["branch"] = branch
    try:
        commits = api_get(
            f"https://api.github.com/repos/{slug}/commits?sha={branch}&per_page=1",
            token,
        )
    except (urllib.error.HTTPError, urllib.error.URLError, OSError) as exc:
        info["status"] = f"error: {exc}"
        return info
    if not commits:
        info["status"] = "empty"
        return info
    head = commits[0]
    info["head_sha"] = head["sha"]
    info["head_date"] = head.get("commit", {}).get("author", {}).get("date", "")[:10]

    m = COMMIT_RE.search(row["version"])
    if not m:
        info["status"] = "uncomparable"
        return info
    learned = m.group(1)
    info["learned_sha"] = learned
    try:
        cmp = api_get(
            f"https://api.github.com/repos/{slug}/compare/{learned}...{head['sha']}",
            token,
        )
    except (urllib.error.HTTPError, urllib.error.URLError, OSError) as exc:
        info["status"] = f"uncomparable: {exc}"
        return info
    info["ahead"] = int(cmp.get("ahead_by", 0))
    info["status"] = "behind" if info["ahead"] > 0 else "up-to-date"
    return info


def render_section(results: list[dict]) -> str:
    """生成「需学习」章节内容（含首尾标记）。"""
    lines = [MARKER_START, "", "## 需学习", ""]
    behind = [r for r in results if r["status"] == "behind"]
    if not behind:
        lines.append("> 暂无。上游有新提交时，本表由 CI 自动刷新（见 `.github/workflows/learn-watch.yml`）。")
    else:
        lines.append("> 上游有新提交、但还没跟进学习的活跃仓库（由 CI 自动生成，勿手改本表）：")
        lines.append("")
        lines.append("| 仓库 | 上游有新提交 | 学到版本 | 最后跟进 |")
        lines.append("|---|---|---|---|")
        for r in behind:
            learned = r.get("learned_sha") or "—"
            lines.append(
                f"| [{r['name']}]({r['url']}) | {r['head_date']} · {r['ahead']} 个新提交 | {learned} | {r.get('last', '—')} |"
            )
    lines += ["", MARKER_END]
    return "\n".join(lines) + "\n"



def upsert_section(text: str, section: str) -> str:
    """把「需学习」章节插到「学习登记表」之后；已存在则原位替换。"""
    if MARKER_START in text and MARKER_END in text:
        start = text.index(MARKER_START)
        end = text.index(MARKER_END) + len(MARKER_END)
        return text[:start] + section + text[end:]
    anchor = "\n## 学习登记表"
    idx = text.find(anchor)
    if idx == -1:
        return text + "\n\n" + section + "\n"
    # 找到「学习登记表」这一节的结尾（下一个 '---' 分隔线之前）
    tail = text[idx:]
    m = re.search(r"\n---\n", tail)
    insert_at = idx + (m.start() + 1 if m else len(tail))
    return text[:insert_at] + "\n" + section + "\n\n" + text[insert_at:]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--learned", default="LEARNED.md")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    with open(args.learned, encoding="utf-8") as fh:
        text = fh.read()
    rows = parse_active_rows(text)
    if not rows:
        print("LEARNED.md 里没找到活跃仓库行", file=sys.stderr)
        return 1

    results = []
    for r in rows:
        try:
            results.append(check_row(r, token))
        except (urllib.error.HTTPError, urllib.error.URLError, OSError) as exc:
            results.append({"name": r["name"], "url": r["url"], "slug": repo_slug(r["url"]),
                            "status": f"error: {exc}", "ahead": None, "head_sha": "",
                            "head_date": "", "learned_sha": ""})
    behind = [r for r in results if r["status"] == "behind"]
    for r in results:
        extra = f" (+{r['ahead']} 提交)" if r["status"] == "behind" else ""
        print(f"{r['name']}: {r['status']}{extra} | head={r['head_sha'][:8]}")

    section = render_section(results)
    print("\n" + section)

    if args.write:
        new_text = upsert_section(text, section)
        with open(args.learned, "w", encoding="utf-8", newline="") as fh:
            fh.write(new_text)
        print(f"\n已写入 {args.learned}（需学习 {len(behind)} 个）")
    errors = [r for r in results if r["status"] not in ("behind", "up-to-date", "uncomparable", "empty")]
    if not args.write and errors:
        return 3
    if args.write and errors and not behind:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

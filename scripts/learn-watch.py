#!/usr/bin/env python3
"""扫描 LEARNED.md 的活跃仓库：上游分支有新提交就写进「需学习」章节。

用法：
    python scripts/learn-watch.py            # 只打印报告（默认），不改文件
    python scripts/learn-watch.py --write    # 回写 LEARNED.md 的「需学习」章节

纯标准库实现，靠 git ls-remote 读上游引用、按需浅克隆一段历史来数提交，
不用 GitHub REST API，不消耗 Rate Limit（不需要 token）。
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

MARKER_START = "<!-- learn-watch:start -->"
MARKER_END = "<!-- learn-watch:end -->"

# 活跃仓库行：| [name](url) | 首次学习 | 最后跟进 | 学到版本/commit | 项目介绍 |
ROW_RE = re.compile(
    r'^\|\s*\[([^\]]+)\]\((https://github\.com/[^)\s]+)\)\s*\|\s*([^|]*)\|\s*([^|]*)\|\s*([^|]*)\|'
)


def run_git_retry(args: list[str], cwd: str | None = None, timeout: int = 120, attempts: int = 3) -> str:
    """运行 git；出错重试（网络抖动重试几次再放弃）."""
    last_err = None
    for i in range(attempts):
        try:
            return run_git(args, cwd=cwd, timeout=timeout)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError) as exc:
            last_err = exc
            time.sleep(2 + i * 3)
    raise last_err


def run_git(args: list[str], cwd: str | None = None, timeout: int = 120) -> str:
    """运行 git，返回 stdout 文本；失败时抛 CalledProcessError."""
    return subprocess.run(
        ["git", "-c", "core.askPass=true", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
    ).stdout.strip()


def run_git_rc(args: list[str], cwd: str | None = None, timeout: int = 120):
    """运行 git，返回 (returncode, stdout, stderr)."""
    proc = subprocess.run(
        ["git", "-c", "core.askPass=true", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def parse_active_rows(text: str) -> list[dict]:
    """从「学习登记表」读活跃仓库行，忽略「非活跃来源」章节."""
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
    """https://github.com/owner/repo → owner/repo"""
    path = url.split("github.com/", 1)[1].rstrip("/")
    parts = path.split("/")
    return "/".join(parts[:2])


def branch_refs(slug: str) -> dict[str, str]:
    """`git ls-remote --symref` 取远程默认分支对应的主分支引用与头部."""

    def ls(fmt: str) -> str:
        return run_git_retry(["ls-remote", f"git@github.com:{slug}.git", "refs/heads/main", "refs/heads/master"])

    out = ls("")
    heads: dict[str, str] = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].startswith("refs/heads/"):
            heads[parts[1].split("/")[-1]] = parts[0]
    head = run_git_retry(["ls-remote", "--symref", f"git@github.com:{slug}.git", "HEAD"])
    default_branch = ""
    for line in head.splitlines():
        if line.startswith("ref: ") and line.endswith("HEAD"):
            default_branch = line[len("ref: refs/heads/"):-len(" HEAD")].strip()
    # 拿默认分支的远端 SHA：用 ls-remote 指定该分支
    if default_branch:
        one = run_git_retry(["ls-remote", f"git@github.com:{slug}.git", f"refs/heads/{default_branch}"])
        if one:
            heads = {default_branch: one.split()[0]}
    return {"default_branch": default_branch, "heads": heads}


def count_ahead(slug: str, branch: str, base: str, head_sha: str) -> dict:
    """浅克隆，数 base 之后 head 上的提交数，并取每条提交摘要.

    浅克隆只拉回 depth 内的历史；先取 head 的 depth=50 看够不够数到 base，
    不够再放大 depth 重来。
    """
    info = {"ahead": 0, "commits": [], "head_date": "", "head_sha": head_sha}
    tmp = tempfile.mkdtemp(prefix="sw-watch-", dir=os.environ.get("TMPDIR") or None)
    try:
        repo_dir = os.path.join(tmp, "repo")
        for depth in (50, 200):
            rc, out, err = run_git_rc(
                [
                    "clone",
                    "--bare",
                    "--filter=blob:none",
                    "--single-branch",
                    "--branch",
                    branch,
                    "--depth",
                    str(depth),
                    "--quiet",
                    f"git@github.com:{slug}.git",
                    repo_dir,
                ],
                timeout=180,
            )
            if rc != 0:
                return {**info, "error": err[:200]}
            rc2, _, _ = run_git_rc(["merge-base", "--is-ancestor", base, head_sha], cwd=repo_dir)
            if rc2 != 0:
                # base 不在浅历史里，或压根不是祖先：没法在本地比较
                if depth == 50:
                    continue
                return {**info, "error": f"base {base[:7]} 不在浅克隆历史内"}
            log = run_git(
                ["log", "--format=%H%x09%ad%x09%s", "--date=short", f"{base}..{head_sha}"],
                cwd=repo_dir,
            )
            rows = []
            for line in log.splitlines():
                parts = line.split("\t")
                if len(parts) == 3:
                    rows.append({"sha": parts[0], "date": parts[1], "subject": parts[2]})
            if rows:
                info["commits"] = rows
                info["ahead"] = len(rows)
                info["head_date"] = rows[0]["date"]
            break
    except subprocess.TimeoutExpired:
        return {**info, "error": "timeout"}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return info


def check_row(row: dict) -> dict:
    """返回 {name,url,slug,status,ahead,head_sha,head_date,learned_sha,commits}."""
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
        "commits": [],
    }
    m = re.search(r"\b[0-9a-f]{7,40}\b", row["version"])
    learned = m.group(0) if m else ""
    info["learned_sha"] = learned
    try:
        refs = branch_refs(slug)
    except (subprocess.TimeoutExpired, OSError) as exc:
        info["status"] = f"error: {exc}"
        return info
    branch = refs["default_branch"]
    info["branch"] = branch
    if branch not in refs["heads"]:
        info["status"] = f"no-branch ({branch})"
        return info
    head_sha = refs["heads"][branch]
    info["head_sha"] = head_sha
    if learned and (head_sha.startswith(learned) or learned.startswith(head_sha[:7])):
        info["status"] = "up-to-date"
        return info
    if learned:
        ahead = count_ahead(slug, branch, learned, head_sha)
        if ahead.get("error"):
            info["status"] = f"error: {ahead['error']}"
            return info
        info["ahead"] = ahead["ahead"]
        info["head_date"] = ahead["head_date"]
        info["commits"] = ahead["commits"][:20]
        info["status"] = "behind" if (ahead["ahead"] or 0) > 0 else "up-to-date"
        return info
    # 表里没记 commit（只写「main 分支」之类的行）：至少拿到上游 HEAD 日期，标成需确认
    detail = count_ahead(slug, branch, "HEAD~1", head_sha)
    info["head_date"] = detail.get("head_date", "")
    info["status"] = "uncomparable"
    return info


def render_section(results: list[dict], label_len: int = 24) -> str:
    """生成「需学习」章节内容（含首尾标记）."""
    lines = [MARKER_START, "", "## 需学习", ""]
    behind = [r for r in results if r["status"] == "behind"]
    if not behind:
        lines.append("> 暂无。上游有新提交时，本表由 CI 自动刷新（见 `.github/workflows/learn-watch.yml`）。")
    else:
        lines.append("> 上游有新提交、但还没跟进学习的活跃仓库（由 CI 自动生成，勿手改本表）：")
        lines.append("")
        lines.append("| 仓库 | 上游分支 | 新提交 | 学到版本 | 最后跟进 |")
        lines.append("|---|---|---|---|---|")
        for r in behind:
            learned = r.get("learned_sha") or "—"
            lines.append(
                f"| [{r['name']}]({r['url']}) | {r.get('branch', '—')} | "
                f"{r['ahead']} 个（{r['head_date']}） | {learned} | {r.get('last', '—')} |"
            )
            for c in r.get("commits") or []:
                subj = c["subject"]
                if len(subj) > 80:
                    subj = subj[:79] + "…"
                lines.append(f"| {c['sha'][:7]} | {c['date']} | {subj} |  |  |")
    lines += ["", MARKER_END]
    return "\n".join(lines) + "\n"


def upsert_section(text: str, section: str) -> str:
    """把「需学习」章节插到「学习登记表」之后；已存在则原位替换."""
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

    with open(args.learned, encoding="utf-8") as fh:
        text = fh.read()
    rows = parse_active_rows(text)
    if not rows:
        print("LEARNED.md 里没找到活跃仓库行", file=sys.stderr)
        return 1

    results = [check_row(r) for r in rows]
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 AI HOT 的「精选」镜像成 Hexo 专栏页面 source/selected/index.md。

数据源 /api/v1/items 覆盖最近 7 天，接口默认即返回 selected 集合；
这里仍显式过滤 selected=true，防止上游默认行为变化。
"""
import gzip
import json
import os
import re
import urllib.request
from datetime import datetime, timedelta, timezone

API = "https://aihot.news/api/v1/items?limit=100"
SOURCE = "https://aihot.news/selected"
ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "source", "selected", "index.md")
BJS = timezone(timedelta(hours=8))


def fetch():
    # AIHOT 接口只发压缩内容，不带 Accept-Encoding 会 406
    req = urllib.request.Request(API, headers={
        # 程序化定时同步必须用 aihot-api UA;旧 aihot-skill/1.2.1 已退役,会被 410 拦截。
        "User-Agent": "aihot-api/2.0.0",
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
        if resp.headers.get("Content-Encoding", "").lower() == "gzip":
            raw = gzip.decompress(raw)
        return json.loads(raw.decode("utf-8"))


def esc(s):
    return re.sub(r"([\[\]|])", r"\\\1", (s or "").strip())


def clip(s, n=180):
    t = re.sub(r"\s+", " ", (s or "").strip())
    return t if len(t) <= n else t[:n] + "…"


def beijing(iso):
    dt = datetime.fromisoformat((iso or "").replace("Z", "+00:00"))
    return dt.astimezone(BJS)


def main():
    data = fetch()
    items = [x for x in (data.get("items") or []) if x.get("selected")]
    items.sort(key=lambda x: x.get("publishedAt") or "", reverse=True)

    groups = {}
    for x in items:
        dt = beijing(x.get("publishedAt"))
        groups.setdefault(dt.strftime("%Y-%m-%d"), []).append((dt, x))

    total = len(items)
    now = datetime.now(BJS)
    L = []
    L.append("---")
    L.append("title: AI 精选")
    L.append("date: %s 09:00:00" % now.strftime("%Y-%m-%d"))
    L.append("permalink: /selected/")
    L.append("comments: false")
    L.append('description: "AI HOT 精选栏目镜像，收录最近 7 天的精选 AI 资讯，含推荐理由与 AI 评分。"')
    L.append("---")
    L.append("")
    L.append("> 本页镜像自 [AI HOT 精选](%s)，自动同步最近 7 天内容，每天更新。" % SOURCE)
    L.append(">")
    L.append("> 共 %d 条 · %d 天，按发布时间倒序。" % (total, len(groups)))
    L.append("")

    for day in sorted(groups.keys(), reverse=True):
        L.append("## %d 月 %d 日（%d 条）" % (
            groups[day][0][0].month, groups[day][0][0].day, len(groups[day])))
        L.append("")
        for dt, x in groups[day]:
            L.append("### %s · %s" % (dt.strftime("%H:%M"), esc(x.get("title") or "")))
            L.append("")
            meta = ["`%s`" % dt.strftime("%H:%M"),
                    "`%s`" % esc((x.get("source") or {}).get("name") or "AI HOT")]
            if x.get("score") is not None:
                meta.append("评分 %s" % x["score"])
            if x.get("category"):
                meta.append("分类 %s" % x["category"])
            L.append(" · ".join(meta))
            L.append("")
            if x.get("summary"):
                L.append(clip(x["summary"]))
                L.append("")
            if x.get("reason"):
                L.append("> **推荐理由**：%s" % esc(clip(x["reason"], 220)))
                L.append("")
            url = (x.get("links") or {}).get("aihot") or (x.get("links") or {}).get("original") or ""
            if url:
                L.append("[阅读原文 →](%s)" % url)
                L.append("")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("[✓] %s  %d 条 / %d 天" % (OUT, total, len(groups)))


if __name__ == "__main__":
    main()

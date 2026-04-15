"""
MCP Resource 定义 — 将 OpenSoul 的持久化数据暴露为标准 MCP Resource

Agent 可通过 resource:// 协议访问记忆库、技能库、轨迹日志等数据。
"""

from pathlib import Path
from typing import Any
from mcp.types import Resource, ResourceTemplate

# ─── Resource URI 前缀 ─────────────────────────────────────────────────────────
URI_PREFIX = "opensoul://"


def list_resources(workdir: Path | None) -> list[Resource]:
    """返回所有可用的 MCP Resource"""
    resources = []

    if workdir is None:
        return resources

    base = workdir

    # 核心文件
    for fname, rtype in [
        ("memory/MEMORY.md", "long-term memory"),
        ("memory/USER.md", "user profile"),
        ("memory/daily/.md", "daily logs"),
        ("skills/", "skill library"),
        ("trajectories/trajectories.jsonl", "trajectory log"),
        ("trajectories/failed.jsonl", "failed task log"),
        ("insights/latest.md", "insights report"),
    ]:
        p = base / fname
        if fname.endswith("/"):
            if p.exists():
                resources.append(Resource(
                    uri=f"{URI_PREFIX}{fname.rstrip('/')}",
                    name=fname.rstrip("/"),
                    description=f"OpenSoul {rtype}",
                    mimeType="application/json" if "jsonl" in fname else "text/markdown",
                ))
        elif p.exists():
            resources.append(Resource(
                uri=f"{URI_PREFIX}{fname}",
                name=fname.split("/")[-1],
                description=f"OpenSoul {rtype}",
                mimeType="application/json" if "jsonl" in fname else "text/markdown",
            ))

    return resources


async def read_resource(uri: str, workdir: Path | None) -> str:
    """读取指定 Resource 的内容"""
    if workdir is None:
        return "请先调用 opensoul_init 初始化工作区"

    # 解析 uri: opensoul://memory/MEMORY.md → memory/MEMORY.md
    path_str = uri.replace(URI_PREFIX, "")
    p = workdir / path_str

    if not p.exists():
        return f"Resource 不存在: {uri}"

    if p.is_file():
        return p.read_text(encoding="utf-8")
    elif p.is_dir():
        # 目录：列出所有 .md 和 .jsonl 文件
        files = sorted(p.rglob("*.md")) + sorted(p.rglob("*.jsonl"))
        return "\n".join(f"- {f.relative_to(p)}" for f in files[:50])

    return "不支持的资源类型"

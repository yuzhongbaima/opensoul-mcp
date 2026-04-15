"""
OpenSoul MCP Server — 核心入口

基于 Model Context Protocol (MCP)，为任意 LLM Agent 提供：
  - 多层记忆系统（长期记忆 + 用户画像）
  - 结构化上下文压缩
  - 轨迹学习（成功/失败日志）
  - 双 Peer 辩证用户建模
  - 技能管理系统

使用方式：
  1. Claude Desktop: 配置 ~/.claude-desktop/mcp.json
  2. Cursor: 配置 .cursor/mcp.json
  3. Cline: 配置 ~/.cline/mcp_settings.json
  4. 直接运行: python -m opensoul_mcp.server
"""

import os
from pathlib import Path
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    ToolsListRequest,
    ToolsListResult,
    ToolsCallRequest,
    ToolsCallResult,
    ResourcesListRequest,
    ResourcesListResult,
    ResourcesReadRequest,
    ResourcesReadResult,
)
import asyncio

from . import __version__
from .tools import TOOLS, call_tool, set_workdir
from .resources import list_resources, read_resource


# ─── Server 实例 ───────────────────────────────────────────────────────────────

_app = Server("opensoul-mcp")
_workdir: Path | None = None


def set_workdir_global(path: Path):
    global _workdir
    _workdir = path
    set_workdir(path)


# ─── MCP 协议处理器 ────────────────────────────────────────────────────────────

@_app.list_tools()
async def list_tools(request: ToolsListRequest) -> ToolsListResult:
    """列出所有可用工具"""
    return ToolsListResult(tools=TOOLS)


@_app.call_tool()
async def call_tool_handler(request: ToolsCallRequest) -> ToolsCallResult:
    """执行工具调用"""
    results = []
    for call in request.params.calls:
        content_list = await call_tool(call.name, dict(call.arguments))
        results.append({
            "content": content_list,
            "isError": any(
                hasattr(c, "type") and c.type == "text" and c.text.startswith("错误:")
                for c in content_list
            ),
        })
    return ToolsCallResult(results=results)


@_app.list_resources()
async def list_resources_handler(request: ResourcesListRequest) -> ResourcesListResult:
    """列出所有可用 Resource"""
    return ResourcesListResult(resources=list_resources(_workdir))


@_app.read_resource()
async def read_resource_handler(request: ResourcesReadRequest) -> ResourcesReadResult:
    """读取 Resource 内容"""
    content = await read_resource(request.params.uri, _workdir)
    return ResourcesReadResult(contents=[{
        "uri": request.params.uri,
        "mimeType": "text/plain",
        "text": content,
    }])


# ─── 启动入口 ──────────────────────────────────────────────────────────────────

async def main(workdir: Path | None = None, host: str = "localhost", port: int = 8765):
    """启动 MCP Server"""
    global _workdir

    if workdir:
        set_workdir_global(workdir)

    # 从环境变量读取工作区
    if _workdir is None:
        env_workdir = Path(__file__).parent / "workspace"
        if env_workdir.exists() or os.environ.get("OPENSoul_AUTOINIT"):
            set_workdir_global(env_workdir)

    async with stdio_server() as (read, write):
        await _app.run(
            read,
            write,
            _app.create_initialization_options(),
        )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="OpenSoul MCP Server")
    parser.add_argument("--workdir", type=str, default=None, help="工作区目录路径")
    parser.add_argument("--host", type=str, default="localhost")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    workdir = Path(args.workdir).resolve() if args.workdir else None
    asyncio.run(main(workdir=workdir, host=args.host, port=args.port))

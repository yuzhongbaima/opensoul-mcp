"""
MCP 工具定义 — 将 OpenSoul 核心能力封装为标准 MCP 工具

每个工具对应一个 OpenSoul 子系统操作，Agent 可通过 MCP 协议直接调用。
"""

import sys, json
from pathlib import Path
from typing import Any
from datetime import datetime
from mcp.types import Tool, TextContent

# ─── OpenSoul 核心模块延迟导入 ─────────────────────────────────────────────────
# 允许 MCP Server 在没有完整 opensoul 环境时仍可启动（工具按需加载）


def _load_opensoul():
    """动态导入 OpenSoul，失败时返回 mock 用于文档展示"""
    try:
        sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "opensoul"))
        from context_compressor import ContextCompressor, CompressionConfig
        from memory_manager import MemoryManager
        from trajectory_logger import TrajectoryLogger
        from dual_peer import DualPeerUserModeler
        from skill_manager import SkillManager
        from insights import InsightsEngine
        return {
            "ContextCompressor": ContextCompressor,
            "CompressionConfig": CompressionConfig,
            "MemoryManager": MemoryManager,
            "TrajectoryLogger": TrajectoryLogger,
            "DualPeerUserModeler": DualPeerUserModeler,
            "SkillManager": SkillManager,
            "InsightsEngine": InsightsEngine,
        }
    except ImportError as e:
        return {"_error": str(e)}


_OPENSoul = None  # 延迟初始化


def _get(name: str):
    global _OPENSoul
    if _OPENSoul is None:
        _OPENSoul = _load_opensoul()
    if "_error" in _OPENSoul:
        raise RuntimeError(f"OpenSoul 未安装: {_OPENSoul['_error']}")
    return _OPENSoul[name]


# ─── 工具元数据定义 ───────────────────────────────────────────────────────────

TOOLS: list[Tool] = [
    # ── 记忆系统 ──────────────────────────────────────────────────────────────
    Tool(
        name="memory_save",
        description="将信息保存到 Agent 的长期记忆。触发时机：完成重要任务、学习新知识、用户透露偏好。自动去重（相同内容哈希不会重复写入）。",
        inputSchema={
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "enum": ["identity", "project", "knowledge", "preference", "convention"],
                    "description": "记忆分类：identity=身份定位, project=核心项目, knowledge=长期知识, preference=用户偏好, convention=项目约定"
                },
                "key": {"type": "string", "description": "记忆的关键标识（如 'STAR-CCM+ 路径'）"},
                "value": {"type": "string", "description": "要保存的具体内容"},
                "expires_days": {"type": "integer", "description": "过期天数（可选，默认永不过期）"}
            },
            "required": ["category", "key", "value"]
        }
    ),
    Tool(
        name="memory_search",
        description="全量搜索 Agent 记忆库。使用语义 + 关键词混合搜索，返回所有匹配的记忆条目及其相关性评分。",
        inputSchema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索查询（如 'STAR-CCM+ 提交脚本'）"},
                "top_k": {"type": "integer", "description": "返回条数，默认5"},
                "category": {"type": "string", "description": "可选：限定分类"}
            },
            "required": ["query"]
        }
    ),
    Tool(
        name="memory_recall",
        description="精准回溯特定记忆条目。用于 Agent 需要读取某个具体记忆时（如 '上次配置的 STAR-CCM+ 版本是什么？'）。",
        inputSchema={
            "type": "object",
            "properties": {
                "key": {"type": "string", "description": "记忆的 key"}
            },
            "required": ["key"]
        }
    ),

    # ── 上下文压缩 ────────────────────────────────────────────────────────────
    Tool(
        name="context_compress",
        description="对当前对话上下文进行结构化压缩。非简单截断，而是 LLM 生成 6 字段结构化摘要（Goal / Completed / State / Decisions / Pending / Remaining），保留语义完整性。Token 超限时自动触发。",
        inputSchema={
            "type": "object",
            "properties": {
                "messages": {
                    "type": "array",
                    "description": "对话消息列表，格式: [{role: 'user'|'assistant', content: '...'}]; 支持嵌套 like [{role:'user',content:[{type:'text',text:'...'}]}]"
                },
                "max_tokens": {"type": "integer", "description": "压缩后最大 Token 数，默认 2000"},
                "model": {"type": "string", "description": "执行摘要的 LLM 模型，默认继承 Agent 模型"}
            },
            "required": ["messages"]
        }
    ),

    # ── 轨迹学习 ─────────────────────────────────────────────────────────────
    Tool(
        name="trajectory_log",
        description="记录一次 Agent 行为轨迹。触发时机：每个任务开始（start）和结束（end）。日志包含完整对话、工具调用序列、最终结果，可用于 RL 训练数据积累和失败原因分析。",
        inputSchema={
            "type": "object",
            "properties": {
                "event": {"type": "string", "enum": ["start", "end"], "description": "事件类型"},
                "task_name": {"type": "string", "description": "任务名称"},
                "messages": {"type": "array", "description": "完整消息历史"},
                "tools_used": {"type": "array", "description": "使用的工具列表"},
                "outcome": {"type": "string", "enum": ["success", "partial", "failed"], "description": "任务结果"},
                "error": {"type": "string", "description": "失败原因（可选）"}
            },
            "required": ["event", "task_name"]
        }
    ),
    Tool(
        name="trajectory_find",
        description="查找相似历史任务轨迹。基于语义相似度搜索，找到过去完成过的类似任务，提取成功模式和失败教训供当前任务参考。",
        inputSchema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "任务描述"},
                "top_k": {"type": "integer", "description": "返回数量，默认3"}
            },
            "required": ["query"]
        }
    ),
    Tool(
        name="trajectory_stats",
        description="查看轨迹学习统计。返回各分类任务数量、平均成功率、最近失败案例原因汇总。",
        inputSchema={
            "type": "object",
            "properties": {}
        }
    ),

    # ── 双 Peer 用户画像 ──────────────────────────────────────────────────────
    Tool(
        name="peer_model_update",
        description="更新双 Peer 用户画像。Owner Peer = 用户视角观察；Agent Peer = Agent 自评。两个视角辩证结合生成更准确的画像洞察。",
        inputSchema={
            "type": "object",
            "properties": {
                "peer": {"type": "string", "enum": ["owner", "agent"], "description": "哪个 Peer 的视角"},
                "observation": {"type": "string", "description": "观察内容"}
            },
            "required": ["peer", "observation"]
        }
    ),
    Tool(
        name="peer_model_get",
        description="获取当前用户画像洞察。由双 Peer 系统综合生成，包含用户风格、偏好、行动模式的辩证分析。",
        inputSchema={
            "type": "object",
            "properties": {}
        }
    ),

    # ── 技能系统 ──────────────────────────────────────────────────────────────
    Tool(
        name="skill_create",
        description="从历史经验中自动创建可复用技能。将 Agent 在某次任务中积累的成功方法论固化为标准技能，其他任务可一键调用。",
        inputSchema={
            "type": "object",
            "properties": {
                "skill_name": {"type": "string", "description": "技能名称"},
                "trigger_words": {"type": "array", "description": "触发词列表（如 ['STAR-CCM+ 提交', 'HPC 作业']）"},
                "description": {"type": "string", "description": "技能描述"},
                "instructions": {"type": "string", "description": "详细操作步骤"}
            },
            "required": ["skill_name", "description"]
        }
    ),
    Tool(
        name="skill_find",
        description="根据任务描述查找最匹配的已创建技能。返回技能名称、触发词、完整指令。",
        inputSchema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "任务描述"}
            },
            "required": ["query"]
        }
    ),
    Tool(
        name="skill_list",
        description="列出当前 Agent 所有可用技能。包括自定义技能和系统内置技能。",
        inputSchema={
            "type": "object",
            "properties": {}
        }
    ),

    # ── 洞察分析 ──────────────────────────────────────────────────────────────
    Tool(
        name="insights_generate",
        description="对指定时间窗口内的所有 Agent 行为生成洞察分析报告。包括：高频使用的工具、最常失败的操作、用户交互模式总结。",
        inputSchema={
            "type": "object",
            "properties": {
                "days": {"type": "integer", "description": "分析天数窗口，默认7"},
                "format": {"type": "string", "enum": ["summary", "detailed"], "description": "报告详细程度"}
            }
        }
    ),

    # ── 初始化 ────────────────────────────────────────────────────────────────
    Tool(
        name="opensoul_init",
        description="初始化 OpenSoul 记忆系统。为新的 Agent/工作区建立完整的记忆基础设施（目录、数据库、文件模板）。只需执行一次。",
        inputSchema={
            "type": "object",
            "properties": {
                "workspace_dir": {"type": "string", "description": "工作区根目录，默认 ./opensoul_workspace"},
                "agent_name": {"type": "string", "description": "Agent 名称"},
                "identity": {"type": "string", "description": "Agent 身份定位简述"}
            }
        }
    ),
]


# ─── 工具执行函数 ─────────────────────────────────────────────────────────────

_workdir: Path | None = None


def set_workdir(path: Path):
    global _workdir
    _workdir = path


def _ensure_workdir():
    if _workdir is None:
        raise RuntimeError("请先调用 opensoul_init 初始化工作区")


async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """执行 MCP 工具，返回 TextContent 列表"""

    try:
        # ── 记忆系统 ────────────────────────────────────────────────────────
        if name == "memory_save":
            _ensure_workdir()
            MM = _get("MemoryManager")
            mm = MM(workspace_dir=_workdir)
            result = mm.save_memory(
                category=arguments["category"],
                key=arguments["key"],
                value=arguments["value"],
                expires_days=arguments.get("expires_days"),
            )
            return [TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]

        if name == "memory_search":
            _ensure_workdir()
            MM = _get("MemoryManager")
            mm = MM(workspace_dir=_workdir)
            results = mm.search_memories(
                query=arguments["query"],
                top_k=arguments.get("top_k", 5),
                category=arguments.get("category"),
            )
            return [TextContent(type="text", text=json.dumps(results, ensure_ascii=False, indent=2))]

        if name == "memory_recall":
            _ensure_workdir()
            MM = _get("MemoryManager")
            mm = MM(workspace_dir=_workdir)
            result = mm.get_memory(arguments["key"])
            return [TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2) if result else "未找到该记忆")]

        # ── 上下文压缩 ──────────────────────────────────────────────────────
        if name == "context_compress":
            from openai import OpenAI
            messages = arguments["messages"]
            # 兼容嵌套 content 格式
            clean_msgs = []
            for m in messages:
                content = m.get("content", "")
                if isinstance(content, list):
                    # 提取所有 text 片段
                    texts = [c["text"] for c in content if isinstance(c, dict) and c.get("type") == "text"]
                    content = "\n".join(texts)
                clean_msgs.append({"role": m["role"], "content": content})

            CC = _get("ContextCompressor")
            cfg = _get("CompressionConfig")
            compressor = CC(config=cfg(
                max_tokens=arguments.get("max_tokens", 2000),
                head_ratio=0.15,
                tail_ratio=0.15,
                tool_ratio=0.10,
                preserve_system=True,
            ))
            model = arguments.get("model") or os.environ.get("OPENAI_MODEL", "gpt-4o")
            # 摘要需要 LLM，这里用模拟返回（真实环境接入 Agent 的 LLM）
            summary = compressor.compress(clean_msgs)
            return [TextContent(type="text", text=summary)]

        # ── 轨迹学习 ─────────────────────────────────────────────────────────
        if name == "trajectory_log":
            _ensure_workdir()
            TL = _get("TrajectoryLogger")
            tl = TL(workspace_dir=_workdir)
            kwargs = {k: v for k, v in arguments.items() if k in [
                "task_name", "messages", "tools_used", "outcome", "error"
            ]}
            result = tl.log_task_end(**kwargs) if arguments["event"] == "end" else tl.log_task_start(arguments["task_name"])
            return [TextContent(type="text", text=f"轨迹已记录: {result.get('trajectory_id', result.get('task_id', 'ok'))}")]

        if name == "trajectory_find":
            _ensure_workdir()
            TL = _get("TrajectoryLogger")
            tl = TL(workspace_dir=_workdir)
            results = tl.find_similar_tasks(arguments["query"], top_k=arguments.get("top_k", 3))
            return [TextContent(type="text", text=json.dumps(results, ensure_ascii=False, indent=2))]

        if name == "trajectory_stats":
            _ensure_workdir()
            TL = _get("TrajectoryLogger")
            tl = TL(workspace_dir=_workdir)
            stats = tl.get_stats()
            return [TextContent(type="text", text=json.dumps(stats, ensure_ascii=False, indent=2))]

        # ── 双 Peer ──────────────────────────────────────────────────────────
        if name == "peer_model_update":
            _ensure_workdir()
            DP = _get("DualPeerUserModeler")
            dp = DP(workspace_dir=_workdir)
            dp.add_observation(arguments["peer"], arguments["observation"])
            return [TextContent(type="text", text="画像已更新")]

        if name == "peer_model_get":
            _ensure_workdir()
            DP = _get("DualPeerUserModeler")
            dp = DP(workspace_dir=_workdir)
            insights = dp.generate_insights()
            return [TextContent(type="text", text=json.dumps(insights, ensure_ascii=False, indent=2))]

        # ── 技能系统 ──────────────────────────────────────────────────────────
        if name == "skill_create":
            _ensure_workdir()
            SM = _get("SkillManager")
            sm = SM(workspace_dir=_workdir)
            result = sm.create_skill(
                name=arguments["skill_name"],
                trigger_words=arguments.get("trigger_words", []),
                description=arguments["description"],
                instructions=arguments.get("instructions", ""),
            )
            return [TextContent(type="text", text=f"技能已创建: {result['skill_id']}")]

        if name == "skill_find":
            _ensure_workdir()
            SM = _get("SkillManager")
            sm = SM(workspace_dir=_workdir)
            results = sm.find_skill(arguments["query"])
            return [TextContent(type="text", text=json.dumps(results, ensure_ascii=False, indent=2))]

        if name == "skill_list":
            _ensure_workdir()
            SM = _get("SkillManager")
            sm = SM(workspace_dir=_workdir)
            skills = sm.list_skills()
            return [TextContent(type="text", text=json.dumps(skills, ensure_ascii=False, indent=2))]

        # ── 洞察 ─────────────────────────────────────────────────────────────
        if name == "insights_generate":
            _ensure_workdir()
            IE = _get("InsightsEngine")
            ie = IE(workspace_dir=_workdir)
            report = ie.generate_report(days=arguments.get("days", 7), detailed=(arguments.get("format") == "detailed"))
            return [TextContent(type="text", text=report)]

        # ── 初始化 ────────────────────────────────────────────────────────────
        if name == "opensoul_init":
            import os
            from opensoul.memory_manager import MemoryManager
            from opensoul.trajectory_logger import TrajectoryLogger
            from opensoul.dual_peer import DualPeerUserModeler
            from opensoul.skill_manager import SkillManager
            from opensoul.insights import InsightsEngine

            workdir = Path(arguments.get("workspace_dir", "./opensoul_workspace")).resolve()
            set_workdir(workdir)
            workdir.mkdir(parents=True, exist_ok=True)

            # 初始化各子系统
            MemoryManager(workspace_dir=workdir)
            TrajectoryLogger(workspace_dir=workdir)
            DualPeerUserModeler(workspace_dir=workdir)
            SkillManager(workspace_dir=workdir)
            InsightsEngine(workspace_dir=workdir)

            # 写 identity
            identity = arguments.get("identity", "")
            if identity:
                mm = MemoryManager(workspace_dir=workdir)
                mm.save_memory(category="identity", key="agent_identity", value=identity)

            return [TextContent(type="text", text=json.dumps({
                "status": "initialized",
                "workspace_dir": str(workdir),
                "agent_name": arguments.get("agent_name", "unnamed"),
                "subsystems": ["MemoryManager", "TrajectoryLogger", "DualPeerUserModeler", "SkillManager", "InsightsEngine"]
            }, ensure_ascii=False, indent=2))]

        return [TextContent(type="text", text=f"未知工具: {name}")]

    except Exception as e:
        import traceback
        return [TextContent(type="text", text=f"错误: {e}\n{traceback.format_exc()}")]


import os  # for context_compress

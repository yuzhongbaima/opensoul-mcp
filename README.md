# OpenSoul MCP Server

> 为任意 LLM Agent 提供**学习与记忆能力**的 MCP (Model Context Protocol) 服务器。
> 基于 [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) 架构提炼，零侵入集成，一键部署。

[![PyPI Version](https://img.shields.io/pypi/v/opensoul-mcp.svg)](https://pypi.org/project/opensoul-mcp/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10+-green.svg)](https://www.python.org/)

---

## 核心能力

| 模块 | 功能 | MCP 工具 |
|------|------|---------|
| **多层记忆** | 长期记忆存储 / 语义搜索 / 跨会话知识共享 | `memory_save`, `memory_search`, `memory_recall` |
| **上下文压缩** | 非截断结构化摘要，保留 Goal/Completed/State/Decisions/Pending/Remaining | `context_compress` |
| **轨迹学习** | 成功/失败日志记录，相似任务查找，RL 训练数据积累 | `trajectory_log`, `trajectory_find`, `trajectory_stats` |
| **双 Peer 画像** | Owner Peer（用户视角）+ Agent Peer（自评）辩证建模 | `peer_model_update`, `peer_model_get` |
| **技能系统** | 经验 → 可复用技能自动转化，技能发现与调用 | `skill_create`, `skill_find`, `skill_list` |
| **洞察分析** | 高频工具 / 失败原因 / 交互模式自动分析 | `insights_generate` |

---

## 支持的 Agent 平台

| 平台 | 集成方式 | 难度 |
|------|---------|------|
| **Claude Desktop** | `~/.claude-desktop/mcp.json` | ⭐ 即装即用 |
| **Cursor** | `.cursor/mcp.json` | ⭐ 即装即用 |
| **Cline** | `~/.cline/mcp_settings.json` | ⭐ 即装即用 |
| **Claude Code** | `~/.claude_desktop_config.json` | ⭐ 即装即用 |
| **WorkBuddy** | Skill 安装 | ⭐ 即装即用 |
| **其他 MCP 兼容 Agent** | 标准 MCP stdio | ⭐ 即装即用 |

---

## 快速安装

### pip 安装

```bash
pip install opensoul-mcp
```

### 手动安装

```bash
git clone https://github.com/opensoul-ai/opensoul-mcp.git
cd opensoul-mcp
pip install -e .
```

---

## Agent 平台配置

### Claude Desktop

编辑 `~/.claude-desktop/mcp.json`（macOS）或 `%APPDATA%\Claude\claude_desktop_config.json`（Windows）：

```json
{
  "mcpServers": {
    "opensoul": {
      "command": "python",
      "args": ["-m", "opensoul_mcp.server"],
      "env": {
        "OPENSoul_AUTOINIT": "1",
        "OPENAI_MODEL": "gpt-4o"
      }
    }
  }
}
```

### Cursor

编辑项目根目录 `.cursor/mcp.json`：

```json
{
  "mcpServers": {
    "opensoul": {
      "command": "python",
      "args": ["-m", "opensoul_mcp.server"],
      "env": {
        "OPENSoul_AUTOINIT": "1"
      }
    }
  }
}
```

### Cline

编辑 `~/.cline/mcp_settings.json`：

```json
{
  "mcpServers": {
    "opensoul": {
      "command": "python",
      "args": ["-m", "opensoul_mcp.server"],
      "env": {
        "OPENSoul_AUTOINIT": "1"
      }
    }
  }
}
```

### Claude Code

编辑 `~/.claude_desktop_config.json`：

```json
{
  "mcpServers": {
    "opensoul": {
      "command": "python",
      "args": ["-m", "opensoul_mcp.server"],
      "env": {
        "OPENSoul_AUTOINIT": "1"
      }
    }
  }
}
```

> 重启 Claude Code 后，Agent 可通过自然语言直接调用记忆和技能工具。

---

## MCP 工具一览

### 记忆系统

```
// 保存一条长期记忆
memory_save(category: "knowledge", key: "STAR-CCM+ 路径", value: "/work/app/...")

// 语义搜索记忆库
memory_search(query: "STAR-CCM+ 提交脚本", top_k: 5)

// 精准回溯特定记忆
memory_recall(key: "STAR-CCM+ 路径")
```

### 上下文压缩

```
// 结构化压缩对话上下文（解决 Token 溢出）
context_compress(messages: [...], max_tokens: 2000)
```

### 轨迹学习

```
// 任务开始时记录
trajectory_log(event: "start", task_name: "分析 Hermes-Agent 架构")

// 任务结束时记录结果
trajectory_log(event: "end", task_name: "分析 Hermes-Agent 架构",
               outcome: "success", tools_used: [...])

// 查找相似历史任务
trajectory_find(query: "STAR-CCM+ 批量提交", top_k: 3)
```

### 双 Peer 用户画像

```
// 用户视角观察
peer_model_update(peer: "owner", observation: "用户偏好直接执行而非反复确认")

// Agent 自评
peer_model_update(peer: "agent", observation: "Agent 发现用户对格式要求极高")

// 获取综合画像洞察
peer_model_get()
```

### 技能系统

```
// 从历史经验创建可复用技能
skill_create(skill_name: "批量论文下载",
             trigger_words: ["下载论文", "批量获取 PDF"],
             description: "使用 Playwright 完成图书馆认证后批量下载",
             instructions: "...")

// 查找最匹配的技能
skill_find(query: "下载论文")

// 列出所有技能
skill_list()
```

---

## 工作区结构

Agent 初始化后，自动创建以下目录结构：

```
opensoul_workspace/
├── memory/
│   ├── MEMORY.md          # 长期记忆（LLM 可读）
│   ├── USER.md            # 用户画像
│   └── daily/             # 每日日志
│       └── YYYY-MM-DD.md
├── trajectories/
│   ├── trajectories.jsonl  # 所有轨迹（ShareGPT 格式）
│   └── failed.jsonl        # 失败轨迹（供 RL 训练）
├── skills/
│   └── *.md               # 可复用技能库
├── insights/
│   └── latest.md          # 洞察分析报告
└── memory.db              # SQLite FTS5 全文索引
```

---

## 与 OpenSoul Python 库的关系

```
┌─────────────────────────────────────────┐
│  Claude Desktop / Cursor / Cline / ...   │
│         （任意 MCP 兼容 Agent）            │
└────────────────┬────────────────────────┘
                 │  MCP stdio / HTTP
                 ▼
┌─────────────────────────────────────────┐
│        opensoul-mcp (本项目)            │
│  MCP Server → 工具封装 → OpenSoul 核心  │
└────────────────┬────────────────────────┘
                 │  Python import
                 ▼
┌─────────────────────────────────────────┐
│  opensoul (独立 Python 库)              │
│  context_compressor / memory_manager /  │
│  trajectory_logger / dual_peer /         │
│  skill_manager / insights                │
└─────────────────────────────────────────┘
```

---

## 开发

```bash
# 克隆
git clone https://github.com/opensoul-ai/opensoul-mcp.git
cd opensoul-mcp

# 安装（含开发依赖）
pip install -e ".[dev]"

# 代码检查
ruff check src/

# 测试
pytest tests/

# 构建发布包
pip build
```

---

## 架构来源

本项目基于 [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) 架构提炼，感谢 NousResearch 开源。

核心设计借鉴：
- **四层记忆体系**：技能 → 持久记忆 → 会话摘要 → 工作上下文
- **ContextCompressor**：非截断结构化摘要，保留语义完整性
- **Honcho 双 Peer**：Owner Peer + Agent Peer 辩证用户建模
- **轨迹学习系统**：ShareGPT JSONL 格式，RL 训练数据积累

---

## License

MIT © OpenSoul

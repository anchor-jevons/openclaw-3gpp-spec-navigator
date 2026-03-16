# 3GPP Spec Navigator

> 面向 5G NR Modem 设计的 3GPP 规范深度检索与工程文档生成工具。
> English version: [README.md](README.md)

### 项目介绍

3GPP Spec Navigator 是一个面向 **5G NR Modem 研发**的 AI Agent 技能（Skill），解决无线芯片开发中最耗时的核心问题：从 3GPP 规范中提取准确、完整的工程信息，并生成可直接使用的工程文档。

**它解决什么问题**：一个 NR 功能（例如 PUSCH）的规范性定义分散在 3–4 个规范中（38.211、38.212、38.214、38.321）。手动找齐所有相关 clause、提取规范性表格和公式、并综合成工程师可执行的文档，通常需要数天时间。本技能几分钟内完成同样的工作。

**三类用户，三种文档**：

| 用户角色 | 输出文档 | 内容 |
|---------|---------|------|
| 算法工程师 | 算法设计规范 | 规范性流程、完整表格、公式、状态机、溯源矩阵 |
| 系统/芯片架构师 | 架构设计文档 | 功能框图、时序预算、内存估算、硬件/软件分工 |
| RTL/固件工程师 | 实现指导文档 | 合规性要求表、测试向量、寄存器映射、实现权衡 |

**核心能力**：

- **Spec 拓扑解析**：自动确定某个 topic 需要读取哪些规范和 clause（如 "PUSCH" → 38.214 + 38.212 + 38.211 + 38.321，并给出正确的读取顺序）
- **结构化提取**：从官方 3GPP docx 文件中提取段落、**表格**（含表头识别）、公式、图注 — 而非仅提取纯文本
- **跨规范综合**：按照规范间的交叉引用关系，对多个规范的内容进行关联分析
- **全程溯源**：输出文档中每一个结论都标注规范编号 + clause + 版本号

**支持 topic**（v1.0）：PUSCH、PDSCH、PDCCH、PUCCH、PRACH、HARQ、CSI、DMRS、SRS、SSB、Beam Management、功率控制、初始接入、TDD 帧结构、调度、RedCap。

---

### 安装指南

#### 依赖安装

```bash
pip install python-docx
```

Python 3.10+ 完整支持；Python 3.9 也可运行（有小改动）。

#### OpenClaw

将本技能目录放到 OpenClaw 的 skills 文件夹：

```bash
~/.openclaw/skills/3gpp-spec-navigator/
```

OpenClaw 自动发现 skills 目录下的技能。触发关键词定义在 `SKILL.md`（如 `3GPP`、`TS 38.`、`PUSCH`、`芯片设计` 等）。

#### Claude Code

Claude Code 从 `~/.claude/agents/` 目录按需加载 Agent：

```bash
# 方式 A：软链接（推荐，保持同步）
ln -s ~/.openclaw/skills/3gpp-spec-navigator/SKILL.md \
      ~/.claude/agents/3gpp-spec-navigator.md

# 方式 B：直接复制
cp ~/.openclaw/skills/3gpp-spec-navigator/SKILL.md \
   ~/.claude/agents/3gpp-spec-navigator.md
```

在 Claude Code 中通过名称激活：
```
请用 3gpp-spec-navigator 分析 Rel-17 的 PUSCH 处理流程。
```

#### Gemini CLI

```bash
# 复制到 Gemini extensions
cp -r ~/.openclaw/skills/3gpp-spec-navigator \
       ~/.gemini/extensions/3gpp-spec-navigator/

# antigravity
cp SKILL.md ~/.gemini/antigravity/skills/3gpp-spec-navigator.md
```

#### OpenCode

```bash
cp -r ~/.openclaw/skills/3gpp-spec-navigator \
       ~/.config/opencode/agents/3gpp-spec-navigator/
```

---

### 使用方法

#### 如何触发技能

当提示词包含触发关键词时，技能自动激活：
`3GPP`、`TS 38.`、`PUSCH`、`PDSCH`、`PDCCH`、`beam management`、`HARQ`、`Algorithm Design`、`芯片设计` 等。

在支持命名调用的 Agent 中可以显式触发：
```
/3gpp-spec-navigator: 分析 PDCCH 盲检需求
```

#### 自然语言使用示例

直接用自然语言描述需求，技能负责找规范、提取内容、生成文档：

```
"详细分析 5G NR PUSCH 的处理流程，我需要算法工程师版本的规范文档，
包含所有 MCS 参数表和 TBS 计算公式"

"我是芯片架构师，给我 HARQ 的 FR1 时序要求，
需要从规范推导出内存 buffer 的大小计算过程"

"RedCap 在 Rel-17 到 Rel-18 有哪些算法上的主要变化？
我需要算法工程师视角的分析"

"快速查一下 TS 38.214 Table 5.1.3.1-2 的内容"

"帮我生成 PDCCH 盲检的 RTL 工程师实现指导文档，
包含合规性测试向量"
```

#### 三阶段执行过程

**阶段 1 — Spec 拓扑解析**
技能运行 `spec_graph.py` 确定需要读取哪些规范和 clause，然后向你展示提取计划，**等待你确认后**再开始下载。你可以接受计划、增加规范、或调整版本号。

**阶段 2 — 结构化提取**
对确认计划中的每个规范：`fetch.py` 从官方 FTP 下载 ZIP，`parser.py` 从 docx 中提取段落、表格、公式。规范缓存在 `~/3gpp_spec_library/`，同一规范第二次调用不需要重新下载。

**阶段 3 — 文档生成**
按照你的角色（algorithm / architecture / implementation）选择对应模板，将提取内容综合为工程文档。所有结论标注规范 clause 来源；无法自动提取的内容用 `⚠️` 显式标注。

#### 你会得到什么

- 与角色匹配的结构化工程文档
- 规范性表格**完整复现**（绝不用摘要替代表格）
- 公式提取，含变量定义和精度说明
- 无法提取的内容有显式 `⚠️` 标注，不会悄悄丢失
- 溯源矩阵，将每条结论映射到规范条款和版本

---

### 完整示例（可手动测试）

**目标**：获取 PUSCH 的 MCS 表格，算法工程师版本。

**第 1 步 — 测试 Spec 拓扑解析**：
```bash
python3 scripts/spec_graph.py "PUSCH"
```

预期输出：
```
Extraction Plan: Physical Uplink Shared Channel
Read order: 38.214 → 38.212 → 38.211 → 38.321

  1. TS 38.214 [primary]
     Clauses: 5.1, 6.1, 6.2
     Purpose: MCS table, TBS calculation, resource allocation, power control
     Key tables: Table 5.1.3.1-1, Table 5.1.3.1-2, Table 6.1.4.1-1
  ...

Confirm this plan or modify before fetching specs.
```

**第 2 步 — 下载规范**：
```bash
python3 scripts/fetch.py 38.214 17.9.0 --json
```

首次运行从官方 FTP 下载（约 10–30s），后续命中缓存立即返回：
```json
{
  "spec_id": "38.214",
  "doc_version": "17.9.0",
  "extracted_document": "/Users/yourname/3gpp_spec_library/38.214/17.9.0/38214-h90.docx"
}
```

**第 3 步 — 提取表格**：
```bash
# 查看所有 clause 列表
python3 scripts/parser.py ~/3gpp_spec_library/38.214/17.9.0/38214-h90.docx --list-sections

# 提取 MCS clause 的表格
python3 scripts/parser.py ~/3gpp_spec_library/38.214/17.9.0/38214-h90.docx \
    --section 5.1.3 --tables-only
```

预期结果：Table 5.1.3.1-1 和 5.1.3.1-2（MCS index 表格）以 markdown 格式输出，含完整表头和所有数据行。

**第 4 步 — 与 AI Agent 配合使用**：

向 Agent 发送：
```
请用 3gpp-spec-navigator，我是算法工程师。
分析 Rel-17 的 PUSCH 处理流程，生成完整的算法设计规范，
包含所有 MCS 参数表和 TBS 计算公式，每个结论标注规范来源。
```

Agent 按三个阶段执行，最终输出包含完整表格和公式的算法设计规范文档，带有 `[TS 38.xxx §x.x.x]` 格式的溯源标注。

---

### 文件结构

```
3gpp-spec-navigator/
├── SKILL.md                          # Agent 行为指令（加载此文件到你的 Agent）
├── README.md                         # 本文件
├── scripts/
│   ├── fetch.py                      # 从官方 FTP 下载规范 ZIP，解压 docx
│   ├── parser.py                     # 结构化提取：段落 + 表格 + 公式 + 图注
│   ├── spec_graph.py                 # Topic → Spec 依赖图解析引擎
│   └── requirements.txt              # python-docx, requests, beautifulsoup4
├── references/
│   ├── spec-graph.json               # 16 个 NR topic 的 Spec 拓扑图（含跨规范引用）
│   ├── url-patterns.md               # FTP URL 构造规则，版本号编码方法
│   ├── workflow.md                   # 各使用场景的工作流示例
│   └── output-schemas/
│       ├── algorithm-doc.md          # 算法设计规范输出模板
│       ├── architecture-doc.md       # 架构设计文档输出模板
│       └── implementation-doc.md     # 实现指导文档输出模板
```

---

### 规范覆盖范围

| Topic | 主要规范 | 关键内容 |
|-------|---------|---------|
| PUSCH | 38.211, 38.212, 38.214, 38.321 | 波形选择、LDPC 编码、MCS/TBS 表格、MAC 调度 |
| PDSCH | 38.211, 38.212, 38.214 | RE 映射、LDPC、MCS 表格 |
| PDCCH | 38.211, 38.212, 38.213 | CORESET、CCE/REG、Polar 编码、DCI 格式、盲检 |
| PUCCH | 38.211, 38.212, 38.213 | Format 0–4、UCI 编码、HARQ 码本 |
| PRACH | 38.211, 38.213, 38.321 | ZC 序列、RACH 四步流程 Msg1–Msg4 |
| HARQ | 38.212, 38.213, 38.321 | RV 定义、HARQ-ACK 时序、软合并 |
| CSI | 38.211, 38.214 | CSI-RS、CQI/PMI/RI、Type-I/Type-II 码本 |
| DMRS | 38.211, 38.214 | 序列生成、RE 映射、Port/CDM 配置 |
| SRS | 38.211, 38.214 | 探测序列、频率跳变、触发类型 |
| SSB | 38.211, 38.212, 38.213 | PSS/SSS/PBCH 结构、波束扫描 |
| Beam Management | 38.211, 38.213, 38.214, 38.321 | 波束失败检测/恢复、TCI 状态、QCL |
| 功率控制 | 38.213, 38.214 | PUSCH/PUCCH/SRS/PRACH 功控公式 |
| 初始接入 | 38.211, 38.213, 38.321, 38.331 | 小区搜索、RACH、MIB/SIB1 |
| TDD 帧结构 | 38.211, 38.213 | 数字学、时隙格式、DL/UL 切换 |
| 调度 | 38.212, 38.214 | 资源分配 Type 0/1、DCI 字段、RIV 编码 |
| RedCap | 38.213, 38.214, 38.331 | 带宽缩减、半双工 FDD、eRedCap |

---

### 已知限制

- 表格提取质量取决于 docx 的格式规范程度。部分历史版本的 3GPP 文档使用非标准样式，表格可能部分提取。
- 公式提取将 OMML 转换为近似文本。复杂多行公式可能需要人工核对（程序会用 `⚠️` 标注）。
- Spec 拓扑图当前覆盖 NR（Rel-15 到 Rel-18）。LTE（36.xxx）和核心网规范（23.xxx、29.xxx）不在图中，但可通过 `quick_lookup` 访问。
- 下载需要访问 `www.3gpp.org`。一旦缓存，后续完全支持离线使用。

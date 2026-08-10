---
name: test-case-generator
description: 需求文档、测试用例、知识库空间、space、RAG、图谱。用于根据用户提供的新需求文档生成测试用例，并且在输出最终用例前，必须先从指定知识库空间检索历史需求和历史用例作为补充上下文。
---

# 测试用例生成

当用户希望基于新提供的需求文档生成或完善测试用例，并且任务依赖从指定知识库空间中补充检索历史需求和历史用例时，使用此 skill。

## 目标

通过组合以下信息，生成质量更高的测试用例：

1. 用户提供的新需求文档。
2. 指定知识库空间中的历史需求信息。
3. 同一空间中的历史测试用例信息。
4. 如果可用，补充图关系信息，例如上下游实体、概念、模块和依赖链路。

最终输出不能只基于新需求文档，必须显式融合检索得到的历史上下文；只有在检索不可用时，才允许退化为仅基于新文档的结果。

## 必要输入

在编写最终测试用例前，先确认或推断以下输入：

- 新需求文档内容、文件、粘贴文本，或清晰的文档定位方式。
- 目标知识库空间标识。优先从 `.opencode/skills/test-case-generator/scripts/.env` 中的 `LIGHTRAG_SPACE_ID` 获取。
- 用户指定的输出语言。
- 可选项：目标业务模块、平台、优先级、用例模板、测试管理系统格式。

如果 `.env` 和系统环境变量里都缺少 `LIGHTRAG_SPACE_ID`，再用一个简短问题向用户确认。

不要要求用户手工提供功能名或模块名。应先解读新需求文档，由 AI 自行提取：

- 需求原始名称或标题
- 功能名
- 文档中出现的所有模块名
- 核心业务对象
- 关键动作
- 关键约束
- 图谱实体和关系（用于与图数据库关联匹配）

不要只保留 AI 归纳后的简称。若文档里存在完整需求标题、章节标题、模块标题或专有名词，应尽量保留原文名称并用于后续知识库检索。

## 检索策略

在生成最终测试用例前，必须先做上下文检索。

在生成过程中，如果遇到无法确认含义的名称、名词、缩写、业务对象、状态名、模块名或专有术语，不要跳过或自行猜测，应立即追加知识库查询，直到可以解释该术语的业务语义、上下游关系或历史行为。

如果知识库中不存在相关内容，或多轮检索后仍无法确认其含义，必须将该术语记录到最终输出的“缺少知识信息”章节，格式为“缺少 xx 知识信息”，并说明它影响了哪些测试场景的覆盖置信度。

按以下优先级选择检索来源：

1. 当前 skill 自带的本地查询脚本。
2. 当前环境中已可用的项目本地 API 或服务入口。
3. 用户后续新增的 MCP 工具或其他检索集成方式。

不要编造历史事实。如果检索失败（如连接拒绝、超时、认证失败等），必须使用 `question` 工具向用户提示以下内容：

- 说明知识库不可达的具体原因（如连接被拒绝、认证失败、空间无访问权限等）。
- 提供两个选项供用户选择：
  1. **降级继续**：跳过知识库检索，仅基于新需求文档生成测试用例（历史上下文缺失，置信度较低）。
  2. **终止任务**：停止本次测试用例生成，等待知识库恢复后重新执行。

只有当用户明确选择"降级继续"时，才允许退化为仅基于新文档的结果；若用户选择"终止任务"，则停止后续流程并告知用户。

## 内置查询工具

本 skill 已内置适配当前知识库接口的本地查询脚本：

`python .opencode/skills/test-case-generator/scripts/lightrag_query.py`

该脚本直接适配当前项目的接口链路：

1. `POST /api/v1/auth/login`
2. `POST /api/v1/spaces/{space_id}/query`
3. `GET /api/v1/graph/spaces/{space_id}`
4. `GET /api/v1/graph/spaces/{space_id}/entities/{entity_id}`

默认接口地址：

`http://127.0.0.1:8001/api/v1`

脚本会优先自动读取同目录下的：

`.opencode/skills/test-case-generator/scripts/.env`

默认配置项包括：

- `LIGHTRAG_API_BASE`
- `LIGHTRAG_USERNAME`
- `LIGHTRAG_PASSWORD`
- `LIGHTRAG_SPACE_ID`
- `LIGHTRAG_TOP_K`
- `LIGHTRAG_GRAPH_LIMIT`
- `MINERU_API_URL`
- `MINERU_API_KEY`
- `MINERU_MODEL_VERSION`
- `MINERU_LANGUAGE`
- `NEO4J_URI`
- `NEO4J_USER`
- `NEO4J_PASSWORD`
- `MINERU_MODEL_VERSION`
- `MINERU_LANGUAGE`

如果系统环境变量与 `.env` 同时存在，优先使用系统环境变量。

只有在临时覆盖时，才需要在命令行中显式传入 `--username`、`--password`、`--base-url`。

## 文档解析

当用户提供的是非纯文本格式的需求文档（如 PDF、Word、PPT、Excel、图片等），必须先使用 MinerU 解析脚本将其转换为 Markdown 文本，再进行后续的功能提取和知识库检索。

### 支持的文件格式

`.pdf`, `.doc`, `.docx`, `.ppt`, `.pptx`, `.xls`, `.xlsx`, `.png`, `.jpg`, `.jpeg`, `.jp2`, `.webp`, `.gif`, `.bmp`

### 解析命令

```bash
python .opencode/skills/test-case-generator/scripts/mineru_parse.py "<文件路径>"
```

默认输出 Markdown 到 stdout。如需保存到文件：

```bash
python .opencode/skills/test-case-generator/scripts/mineru_parse.py "<文件路径>" --output "<输出路径>.md"
```

### 使用流程

1. 用户提供需求文档文件。
2. 判断文件格式：
   - `.md` / `.txt`：直接读取文件内容。
   - 其他格式（PDF、Word、PPT、Excel、图片等）：使用 `mineru_parse.py` 解析为 Markdown。
3. 从解析后的 Markdown 文本中提取功能名、模块名等信息。
4. 使用提取的信息进行知识库检索和测试用例生成。

### 配置说明

MinerU 配置从 `.opencode/skills/test-case-generator/scripts/.env` 读取：

- `MINERU_API_URL` - MinerU API 地址
- `MINERU_API_KEY` - MinerU API 密钥（必填）
- `MINERU_MODEL_VERSION` - 模型版本，默认 `vlm`
- `MINERU_LANGUAGE` - 文档语言，默认 `ch`

## 内置工具用法

### 1. 查询测试用例生成所需上下文

这是默认首选方式。先由 AI 解读需求文档并提取需求原始名称、功能名和文档中全部模块名，再自动发起多轮检索，拉取历史需求、历史用例、边界/权限规则，并可选补充图谱概览：

```bash
python .opencode/skills/test-case-generator/scripts/lightrag_query.py context \
  --requirement-name "<需求原始名称>" \
  --feature-name "<功能名>" \
  --module-name "<模块名1>" \
  --module-name "<模块名2>" \
  --include-graph
```

这里的 `需求原始名称`、`功能名` 和 `模块名` 默认不由用户手工提供，而是由 AI 从新需求中自动提取后再填入命令。
如果文档里出现多个模块名，必须全量提取并重复传入多个 `--module-name`，而不是只挑一个代表性模块。
这里的 `space_id` 默认也不由用户手工提供，而是优先从 `.env` 中的 `LIGHTRAG_SPACE_ID` 读取。

### 2. 图谱关联上下文查询（推荐）

对需求文本中抽取的实体进行图数据库匹配，并检索相关历史上下文。

**模式一：AI 先抽取实体，再传给脚本（推荐）**

AI 直接从需求文本中抽取实体和关系，保存为 JSON 文件，再传给脚本做图谱匹配和知识库检索：

```bash
# AI 先抽取实体，保存为 extracted.json
# JSON 格式: {"entities":[{"name":"","entity_type":"","description":""}], "relations":[{"source":"","target":"","relation_type":"","description":""}]}
python .opencode/skills/test-case-generator/scripts/graph_context.py "<需求文档路径>.md" --extracted-json extracted.json
```

此模式不需要 `GRAPH_API_KEY`，抽取由 AI 自身完成，脚本只负责图谱匹配和知识库检索。

**模式二：脚本直接调用 LLM 抽取**

也可以让脚本直接调用 LLM 抽取实体（需要 `GRAPH_API_KEY`）：

```bash
python .opencode/skills/test-case-generator/scripts/graph_context.py "<需求文档路径>.md"
```

输出包含：
- `extracted`：从新需求中抽取的实体和关系
- `matched_entities`：与图数据库匹配成功的实体
- `unmatched_entities`：图数据库中未找到的实体
- `entity_details`：匹配实体的详情和关联关系
- `kb_contexts`：基于每个实体从知识库检索的历史上下文

### 3. 发起单次空间查询

```bash
python .opencode/skills/test-case-generator/scripts/lightrag_query.py query \
  --question "找出与该需求相关的历史测试用例" \
  --top-k 5
```

### 4. 获取空间图谱概览

```bash
python .opencode/skills/test-case-generator/scripts/lightrag_query.py graph-overview \
  --limit 20
```

### 5. 获取单个图谱实体详情

```bash
python .opencode/skills/test-case-generator/scripts/lightrag_query.py graph-entity \
  --entity-id <entity_id> \
  --limit 20
```

## 空间查询指引

当存在直接可用的工具或 API 时，不要只发起一次宽泛查询，而应围绕不同主题进行多次聚焦查询。

建议至少覆盖以下查询主题：

1. 与新功能相似的历史需求。
2. 同一模块或流程下已有的历史测试用例。
3. 边界条件、异常处理和负向场景。
4. 相关图谱实体、关联概念，以及上下游影响。
5. 角色、权限、租户隔离和环境差异行为。

如果在本仓库内工作，且后端服务可用，默认优先直接调用本 skill 自带脚本，而不是手工拼接 HTTP 请求。

只有在脚本不可用或需要更细粒度控制时，才直接调用底层接口：

- `POST /api/v1/auth/login`
- `POST /api/v1/spaces/{space_id}/query`
- `GET /api/v1/graph/spaces/{space_id}`
- `GET /api/v1/graph/spaces/{space_id}/entities/{entity_id}`

## 工作方法

按以下顺序执行：

1. 读取用户提供的需求文档。如果是 `.md` / `.txt` 格式直接读取；如果是 PDF、Word、PPT、Excel、图片等格式，使用 `mineru_parse.py` 解析为 Markdown 文本。
2. 阅读并总结新需求，提取需求原始名称、功能名、文档中所有模块名、核心业务对象、参与角色、约束条件、状态流转和验收信号。
3. AI 直接从需求文本中抽取实体和关系，按照以下格式输出 JSON：
   - `entities`：`[{"name":"实体名","entity_type":"类型","description":"描述"}]`
   - `relations`：`[{"source":"源实体","target":"目标实体","relation_type":"关系类型","description":"描述"}]`
   - entity_type 从以下类型中选择：Requirement, Module, Feature, TestScenario, Actor, Constraint, BusinessRule, Risk, Priority, DataEntity, Interface, Process, Technology, Product, Project, Organization, Person, System, Component, Function, Concept, Time, Location, Event, Device, Service, Network, Operation, Document, Field, Software
   - relation_type 从以下类型中选择：BELONGS_TO, DEPENDS_ON, DERIVES_FROM, EXTENDS, IMPLEMENTS, TESTS, COVERS, RELATES_TO, TRIGGERS, FLOWS_TO, CONTRADICTS, HAS_PRIORITY, PART_OF, USES, CONTAINS, INCLUDES, SUPPORTS, ASSIGNS_TO, VALIDATES, VERIFIES, LOCATED_IN, WORKS_WITH, IS_A, HAS, PROVIDES, ENABLES, MANAGES, MONITORS
4. 将抽取结果保存为 JSON 文件，使用 `graph_context.py --extracted-json` 执行图谱匹配和知识库检索。
5. 分析 `graph_context.py` 的输出：
   - `matched_entities`：已匹配的实体及其关联信息，直接作为上下文。
   - `unmatched_entities`：图数据库中未找到的实体，说明这是全新概念，需要在生成用例时特别标注。
   - `kb_contexts`：基于每个实体检索到的历史需求、测试用例和业务规则。
   - `entity_details`：实体的图谱详情和上下游关系。
6. 如果 `graph_context.py` 的结果不足以覆盖所有模块，使用 `lightrag_query.py context` 补充检索。
7. 如果步骤 4~6 中知识库不可达，使用 `question` 工具提示用户选择降级继续或终止任务。
8. 融合新需求与历史上下文。
9. 识别歧义点、缺失规则和潜在风险。
10. 生成完整测试用例。
11. 将假设和信息缺口与最终用例分开展示。

## 执行要求

当所需输入齐全时，默认按以下方式执行：

1. 判断用户提供的文档格式。如果是 `.md` / `.txt` 直接读取；否则先用 `mineru_parse.py` 解析为 Markdown。
2. 将 Markdown 文本保存为临时文件（如 `temp_requirement.md`）。
3. AI 直接从需求文本中抽取实体和关系，保存为 `extracted.json`。
4. 运行 `graph_context.py temp_requirement.md --extracted-json extracted.json`，获取图谱匹配和知识库检索结果。
5. 分析输出结果，重点关注：
   - 匹配到的历史实体及其描述、关联关系。
   - 知识库中检索到的相关历史需求和测试用例。
   - 未匹配到的实体（可能是新功能点，需要重点设计用例）。
6. 如果图谱关联结果对某些模块覆盖不足，用 `lightrag_query.py context` 补充。
7. 基于图谱关联信息和知识库上下文生成测试用例。

不要跳过检索直接写用例。当后端不可达、认证失败或空间无访问权限时，必须先通过 `question` 工具提示用户，由用户决定是降级继续还是终止任务。

## 分析清单

在理解需求时，相关情况下至少检查以下维度：

- 正常主流程
- 分支流程
- 异常处理
- 输入校验
- 边界值
- 状态流转
- 幂等性或重复提交
- 权限与角色差异
- 多租户隔离
- 并发或顺序问题
- 数据一致性与持久化
- 上下游依赖影响
- 与历史行为的兼容性
- 相似旧需求带来的回归风险

## 输出要求

格式仍参考模板文件：

`.opencode/skills/test-case-generator/scripts/testcaseTemplate.xlsx`

最终生成的 `.xlsx` 文件，必须对齐该模板第一个 sheet `用例` 的字段顺序和语义，但不要写入模板本身，而是新建文件。

默认导出脚本：

`python .opencode/skills/test-case-generator/scripts/export_testcases_xlsx.py`

除非用户明确要求其他格式，否则按以下顺序交付结果：

1. 生成 `.xlsx` 文件
2. 生成一份 XMind 树形文本格式文件
3. 测试用例列表摘要
4. 需求理解
5. 检索到的历史上下文
6. 缺少知识信息
7. 风险与歧义
8. 覆盖总结

### 需求理解

总结以下内容：

- 业务目标
- 范围内内容
- 范围外内容
- 关键角色
- 关键规则与约束

### 检索到的历史上下文

清晰区分：

- 历史需求洞察
- 历史测试用例洞察
- 图关系或关联信息洞察
- 哪些检索结果改变或增强了最终测试用例

### 缺少知识信息

如果在生成过程中遇到无法理解、且知识库中也未检索到有效解释的名称、名词、模块或术语，必须单独列出，例如：

- 缺少 xx 知识信息
- 缺少 xx 模块规则知识信息
- 缺少 xx 状态流转知识信息

同时说明这些缺口影响了哪些测试场景、哪些断言只能按低置信度生成。

### 风险与歧义

这里只列出尚未解决的问题，例如：

- 缺失字段约束
- 权限行为不清晰
- 回滚行为未定义
- 历史逻辑存在冲突

### 测试用例列表

优先使用表格，并严格使用模板首个 sheet 的以下 8 列，列顺序不要调整：

| 所属产品 | 所属模块 | 用例标题 | 前置条件 | 优先级 | 用例类型 | 步骤 | 预期 |
|----------|----------|----------|----------|--------|----------|------|------|

字段要求：

- `所属产品`：固定填写 `AiLPHA扩展智能安全运营平台_通用(#926)`，不再根据需求文档动态提取。
- `所属模块`：使用从需求中提取出的模块名，不要留成过于宽泛的占位词。
- `用例标题`：一句话说明场景，需包含动作和目标对象，避免过短或重复。
- `前置条件`：只写执行该用例前必须满足的条件；无特殊前置时可写 `无`。
- `优先级`：使用 `P0`、`P1`、`P2`、`P3`。
- `用例类型`：优先使用模板风格，默认写成 `功能测试`、`异常测试`、`边界测试`、`权限测试`、`回归测试`、`集成测试`、`数据测试` 这类中文类型名，而不是英文 `Type`。
- `步骤`：必须写成模板风格的编号列表，单元格内按 `1. ...`、`2. ...`、`3. ...` 分行描述，不要写成整段话。
- `预期`：必须与步骤对应，单元格内按 `1. ...`、`2. ...`、`3. ...` 分行描述预期结果，不要只写一个笼统结论。

额外规则：

- 不再输出 `编号`、`来源` 这类模板中没有的列。
- 历史上下文来源信息不要塞进表格列里，改放到“检索到的历史上下文”章节中说明。
- 默认直接生成新的 `.xlsx` 文件，而不是只输出可粘贴表格。
- 如果结构化数据里未显式传入 `所属产品`，导出脚本也必须自动补成固定值 `AiLPHA扩展智能安全运营平台_通用(#926)`。
- 如果用户要求导出为可粘贴到 Excel 的内容，仍按上述 8 列输出，确保每一行对应一个用例。
- 生成 Excel 时，先把最终用例整理为结构化 JSON，再调用导出脚本生成文件。
- 为了支持 XMind 树形输出，结构化 JSON 中应尽量补充 `子模块` 和 `场景` 字段；如果未显式提供，允许退化为使用 `所属模块` 和 `用例类型` 分组。

### 生成文件要求

默认输出为新建的 `.xlsx` 文件和一份 XMind 树形文本文件，不写入模板文件本身。

建议命名：

- `<功能名>_测试用例.xlsx`
- 如果功能名不适合做文件名，可使用 `<模块名>_测试用例.xlsx`
- `<功能名>_测试用例_xmind.md`
- 如果功能名不适合做文件名，可使用 `<模块名>_测试用例_xmind.md`

导出步骤：

1. 先完成需求分析和知识库检索。
2. 生成符合 8 列规范的结构化测试用例数据，并尽量补充 `子模块`、`场景` 字段供 XMind 输出使用。
3. 将结构化数据写入一个 JSON 文件。
4. 调用以下命令生成新的 Excel 文件：

```bash
python .opencode/skills/test-case-generator/scripts/export_testcases_xlsx.py \
  --input-json <testcases.json> \
  --output <测试用例.xlsx>
```

5. 再调用以下命令生成 XMind 树形文本文件：

```bash
python .opencode/skills/test-case-generator/scripts/export_testcases_xmind.py \
  --input-json <testcases.json> \
  --output <测试用例_xmind.md>
```

6. XMind 树形文本格式使用以下结构，并参考仓库内 `xmind_to_excel_utils.py` 的字段映射关系：

```text
模块名
├── 子模块1
│   ├── 场景1
│   │   ├── [标题]: 按时间范围筛选
│   │   ├── [步骤]: 1. 默认展示所有事件\n2. 在时间筛选选择【最近30天】
│   │   ├── [预期]: 1. 列表默认显示7天内记录\n2. 列表仅显示30天内记录
│   │   └── [优先级]: P0/P1/P2/P3
│   └── 场景2
└── 子模块2
```

7. 向用户返回生成文件路径，并补充简要摘要。

### 覆盖总结

说明已经覆盖了哪些维度，以及哪些维度因信息不足仍未覆盖。

覆盖总结必须显式说明测试用例是否完整覆盖需求文档的功能点、流程、异常分支、角色差异、状态流转和约束条件；如果未能完整覆盖，必须指出未覆盖位置及原因。

## 质量标准

生成的测试用例应满足：

- 具体、可执行。
- 避免只在措辞上略有变化的重复用例。
- 同时覆盖正向和负向场景。
- 当历史上下文表明存在复用逻辑时，补充回归测试用例。
- 当系统支持空间、共享访问或角色控制时，体现租户隔离和权限差异。
- 明确标识哪些用例来自历史上下文推导，而不是假装全部来自新需求文档。
- 完整覆盖需求文档中出现的模块、子流程、规则、异常、边界、角色和状态变化，不允许只覆盖主流程。

## 当检索失败或结果较弱时

如果知识库服务完全不可达（连接拒绝、超时、认证失败等）：

1. 使用 `question` 工具向用户说明不可达原因，提供"降级继续"和"终止任务"两个选项。
2. 用户选择降级后，明确说明历史上下文缺失，以较低置信度仅基于新文档生成用例。
3. 用户选择终止时，停止后续流程并告知用户等待知识库恢复。

如果检索可用但结果稀疏或噪音较大：

1. 明确说明检索置信度较低。
2. 围绕文档中的完整需求名称、全部模块名、功能名、业务对象名和用户角色缩小查询范围。
3. 分别以"需求导向"和"测试用例导向"重新发起查询。
4. 继续输出当前最佳结果，并将受影响的用例标记为低置信度。

## 示例查询提示词

根据用户请求和当前可用检索工具，调整以下查询提示词：

- `找出该空间内与“{requirement_name}”相关的历史需求、业务规则和变更点`
- `找出该空间内与“{feature_name}”或“{module_name}”相关的历史测试用例、异常场景和回归点`
- `找出该空间图关系中与“{requirement_name}”或“{feature_name}”相关的实体、上下游依赖、权限对象和状态流转`
- `找出与当前新需求最相似的旧需求，并总结差异点`

## 响应行为

使用此 skill 时，不要只停留在方案说明阶段。如果所需输入和工具都可用，就应直接执行检索并产出测试用例。

如果用户已经提供了新需求文本和目标空间，则直接开始执行。

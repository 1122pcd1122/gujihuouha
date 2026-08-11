# 古籍活化系统 (Gujihuohua)

> 基于大模型的古籍智能分析与活化系统 —— 通过 DeepSeek AI 驱动 NER / REL / EXE / ERI 全链路分析，生成人物画像、历史事件群像和白话文章回体故事化表达，让沉睡的古籍文献焕发新生。

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Java](https://img.shields.io/badge/Java-17+-orange.svg)](https://www.oracle.com/java/)
[![Spring Boot](https://img.shields.io/badge/Spring%20Boot-2.7-green.svg)](https://spring.io/projects/spring-boot)
[![Vue](https://img.shields.io/badge/Vue-3-brightgreen.svg)](https://vuejs.org/)
[![Python](https://img.shields.io/badge/Python-3.8+-yellow.svg)](https://www.python.org/)

---

## 目录

- [项目概述](#项目概述)
- [快速开始](#快速开始)
- [API 文档](#api-文档)
- [主要功能模块](#主要功能模块)
- [数据库设计](#数据库设计)
- [工作流程](#工作流程)
- [贡献指南](#贡献指南)
- [许可证](#许可证)
- [最后更新](#最后更新)
- [联系方式](#联系方式)

---

## 项目概述

### 背景

中华古籍卷帙浩繁，蕴含丰富的历史、文学与思想价值，但古文语义晦涩、人物关系复杂、事件线索分散，普通读者难以高效阅读和理解。**古籍活化系统**旨在利用大语言模型对古籍文献进行智能化处理，将艰深的古文转化为结构化数据与通俗叙事，实现古籍的"活化"传播。

### 定位

本系统是一个**前后端分离 + AI 微服务**的综合性古籍智能分析平台，面向古籍研究者、历史爱好者与数字人文方向的开发者，提供从文本上传、预处理、AI 深度分析到可视化呈现的一站式解决方案。

### 核心特性

| 特性 | 说明 |
|------|------|
| **AI 全链路分析** | DeepSeek 大模型驱动 NER / REL / EXE / ERI 四阶段分析，兼容 Reasoning 模式兜底提取 |
| **人物画像** | 提取身份、时代、籍贯、官职、性格、事迹、综合评价等多维度结构化信息 |
| **历史事件群像** | 按事件类型分组深度分析，含时代背景、核心角色、演变过程、事件明细表 |
| **古籍故事化表达** | 将古文改编为白话文章回体叙事，含章节目录与完整正文，通俗流畅有画面感 |
| **分步可视化** | 分析过程分步展示，完成一步即更新进度，前端实时呈现分析链路 |
| **文献库管理** | 文件上传、编码检测、句子分割、按日期归档、元数据管理 |
| **知识图谱** | Neo4j 图数据库支持，人物关系网络可视化（ECharts 力导向图） |
| **新华字典** | 内置汉字、词语、成语、歇后语查询 |

### 技术栈

- **前端**：Vue 3 + Element Plus 2.11 + ECharts 6.0 + Axios
- **Java 后端**：Spring Boot 2.7 + MyBatis-Plus 3.5 + MySQL 8.2 + Neo4j
- **AI 服务**：Python Flask + DeepSeek API (deepseek-v4-flash)
- **运行环境**：Java 17+ / Node.js 16+ / Python 3.8+ / Maven 3.6+

### 分支说明

仓库采用**多分支单服务**结构，main 分支包含前端与 Java 后端，每个 Flask 服务独立成分支：

| 分支 | 内容 | 端口 |
|------|------|------|
| **main** | 前端 Vue3 + Java Spring Boot 后端 + 项目 README | 8080 |
| **ner-flask** | 命名实体识别服务 (NER) | 5001 |
| **rel-flask** | 人物关系抽取服务 (REL) | 5002 |
| **exe-flask** | 事件信息抽取服务 (EXE) | 5003 |
| **eri-flask** | 事件关系识别服务 (ERI) | 5004 |
| **scenery-flask** | 时空聚类服务 | 5005 |
| **pof-flask** | 人物画像服务 (POF) | 5006 |
| **story-flask** | 古籍故事化表达服务 | 5007 |
| **his-flask** | 历史事件群像服务 | 5008 |
| **unified-flask** | AI 统一分析服务 (DeepSeek 全链路) | 5010 |

---

## 快速开始

### 环境要求

| 依赖 | 最低版本 | 用途 |
|------|---------|------|
| JDK | 17 | Java 后端运行 |
| Maven | 3.6 | Java 项目构建 |
| Node.js | 16 | 前端构建 |
| MySQL | 5.7 | 文献与字典数据存储 |
| Neo4j | 4.4 | 人物关系图谱（密码统一 `12345678`） |
| Python | 3.8 | AI 分析服务 |

### 一键启动（推荐）

项目根目录提供 `start.bat`（Windows），双击即可启动前端 (8080) + AI 统一分析服务 (5010)：

```bash
start.bat
```

启动后约 15 秒会自动打开浏览器访问前端。

### 手动启动

#### 1. 启动前端 (Vue3)

```bash
cd gujihuohua_vue
npm install
npm run serve
# 访问 http://localhost:8080
```

#### 2. 启动 Java 后端 (Spring Boot)

先配置数据库连接 `src/main/resources/application.properties`：

```properties
spring.datasource.url=jdbc:mysql://localhost:3306/gujihuohua
spring.datasource.username=root
spring.datasource.password=123456
```

然后运行：

```bash
mvnw.cmd spring-boot:run
# 服务运行在 http://localhost:8080
```

#### 3. 启动 AI 统一分析服务 (Flask)

```bash
# 切换到 unified-flask 分支目录
cd gujihuouha-main-unified-flask

# 复制配置模板并填入 API Key
copy config.example.py config.py
# 编辑 config.py，填入 DEEPSEEK_API_KEY

python app.py
# 服务运行在 http://localhost:5010
```

### AI 服务配置说明

AI 统一分析服务使用 DeepSeek API，需配置 `config.py`：

1. 复制 `config.example.py` 为 `config.py`
2. 填入以下参数：

```python
DEEPSEEK_API_KEY = "sk-xxxxxxxxxxxxxxxxxxxxxxxx"
DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"
AGENT_MODEL = "deepseek-v4-flash"
REQUEST_TIMEOUT = 180
```

3. `config.py` 已被 `.gitignore` 排除，**不会上传到 Git**，可安全保管 API Key

### 数据库初始化

```bash
# 1. 创建 MySQL 数据库
CREATE DATABASE gujihuohua DEFAULT CHARACTER SET utf8mb4;

# 2. 导入表结构与字典数据
# 执行 src/main/resources/sql_file/ 下的 SQL 脚本
# 字典数据位于 src/main/resources/rawData/ (word/ci/idiom/xiehouyu)

# 3. Neo4j 创建数据库实例，密码统一设置为 12345678
```

### 常见问题

| 问题 | 解决方案 |
|------|---------|
| 前端无法访问 | 确认 8080 端口未被占用，`npm run serve` 正常运行 |
| AI 分析返回空 | 检查 `config.py` 中 API Key 是否正确，5010 服务是否启动 |
| EXE/ERI 结果为 0 | DeepSeek Reasoning 模式输出在 `reasoning_content`，系统已内置兜底提取逻辑 |
| MySQL 连接失败 | 检查 `application.properties` 配置、数据库是否已创建 |
| Git 推送失败 | 不要提交 `.bin/.pth` 等大模型文件，已被 `.gitignore` 排除 |

---

## API 文档

### AI 智能分析接口（unified-flask，端口 5010）

#### 1. 获取语料列表

```
GET /api/corpus/list
```

**响应示例**：
```json
{
  "code": 200,
  "data": [
    {"id": "2026-08-10/高祖", "title": "高祖本纪", "category": "史书"}
  ]
}
```

#### 2. NER 命名实体识别

```
POST /api/ner/predict
```

**请求体**：
```json
{
  "text": "高祖，沛丰邑中阳里人，姓刘氏，字季。"
}
```

**响应**：
```json
{
  "entities": {
    "PER": ["高祖", "刘季"],
    "LOC": ["沛", "丰邑", "中阳里"],
    "OFI": [],
    "TIME": []
  }
}
```

#### 3. REL 人物关系抽取

```
POST /api/rel/predict
```

**请求体**：
```json
{
  "text": "高祖，沛丰邑中阳里人，姓刘氏，字季。父曰太公，母曰刘媪。"
}
```

**响应**：
```json
{
  "relations": [
    {"source": "太公", "target": "高祖", "relation": "父子", "source_type": "PER", "target_type": "PER"},
    {"source": "刘媪", "target": "高祖", "relation": "母子", "source_type": "PER", "target_type": "PER"}
  ]
}
```

#### 4. EXE 事件信息抽取

```
POST /api/exe/predict
```

**请求体**：
```json
{
  "text": "高祖，沛丰邑中阳里人，姓刘氏，字季。"
}
```

**响应**：
```json
{
  "events": [
    {
      "event_type": "人物出生",
      "trigger": "中阳里人",
      "event_trigger": "中阳里人",
      "summary": "刘邦出生于沛县丰邑中阳里",
      "event_argument": {
        "Subject": "高祖",
        "Object": "",
        "时间": "",
        "地点": "沛丰邑中阳里"
      }
    }
  ]
}
```

#### 5. ERI 事件关系识别

```
POST /api/eri/predict
```

**请求体**：
```json
{
  "text": "原文",
  "events": [...]
}
```

**响应**：
```json
{
  "event_relations": [
    {"source": "事件1", "target": "事件2", "relation": "因果"},
    {"source": "事件3", "target": "事件4", "relation": "顺承"},
    {"source": "事件5", "target": "事件6", "relation": "并列"}
  ]
}
```

> **约束**：ERI 仅输出 3 种关系类型：**因果 / 并列 / 顺承**

#### 6. 结构化分析报告

```
POST /api/generate-report
```

**请求体**：
```json
{
  "text": "古籍文本内容",
  "entities": {...},
  "relations": [...],
  "events": [...],
  "event_relations": [...]
}
```

**响应包含**：
- `person_profile`：人物画像（身份 / 时代 / 籍贯 / 官职 / 性格 / 事迹 / 综合评价）
- `historical_event_portrait`：历史事件群像（按类型分组深度分析 + 事件明细表）
- `story_expression`：古籍故事化表达（白话文章回体叙事 + 章节目录 + 完整正文）

### Java 后端接口（端口 8080）

#### 文本处理

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/text/process` | 文本上传与句子分割 |
| POST | `/api/text/detect-type` | 文字类型自动检测 |

#### 文献库管理

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/library/save` | 保存文献 |
| GET | `/api/library/list` | 获取文献列表 |
| GET | `/api/library/detail/{id}` | 获取文献详情 |
| DELETE | `/api/library/{id}` | 删除文献 |

#### 字典查询

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/dict/init` | 初始化字典数据 |
| GET | `/api/dict/search?type=word&keyword=高` | 字典搜索（word / ci / idiom / xiehouyu） |

#### 图谱搜索

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/graph/search?keyword=高祖` | 全局图谱搜索 |

### 错误码

| 状态码 | 含义 |
|--------|------|
| 200 | 成功 |
| 400 | 请求参数错误 |
| 500 | 服务内部错误 |
| 503 | AI 服务不可用（API Key 缺失或调用失败） |

---

## 主要功能模块

### 1. AI 智能分析 `AIUnifiedAnalysis.vue`（核心模块）

调用 unified-flask 服务（端口 5010），分步执行古籍智能分析：

1. **NER 命名实体识别** —— 识别人物 (PER)、地点 (LOC)、官职 (OFI)、时间 (TIME) 四类命名实体
2. **REL 人物关系抽取** —— 抽取人物之间、人物与地点/官职之间的关系（父子、君臣、为官、依附、军事对抗等）
3. **EXE 事件信息抽取** —— 抽取事件及其类型、触发词、参与者、时间地点等要素
4. **ERI 事件关系识别** —— 识别事件之间的逻辑关系（因果、并列、顺承）
5. **结构化分析** —— 生成人物画像、历史事件群像、古籍故事化表达

分析过程分步展示，每完成一步即更新进度，前端实时呈现分析链路。UI 提示统一显示为"正在分析"。

### 2. 文本处理 `TextProcess.vue`

- 支持文件上传（TXT / JSON 等多格式）与直接粘贴输入
- 字符编码自动检测（UTF-8 / GBK 等）
- 古文句子自动分割
- 实时预览处理结果

### 3. 文献库管理 `TextLibrary.vue`

- 查看所有已保存文献，按分类、时间筛选
- 查看文献详情，删除文献
- 文献按日期归档存储到 `data-storage/`

### 4. NER 分析 `NerAnalysis.vue`

- 从文献中提取人物、地点、官职、时间等实体
- 实体类型标注与着色展示
- 出现频率统计与可视化

### 5. 关系分析 `RelAnalysis.vue`

- 构建人物关系知识图谱
- 关系类型分类（父子 / 君臣 / 为官 等）
- ECharts 力导向图可视化

### 6. 事件分析 `ExeAnalysis.vue` / `EriAnalysis.vue`

- 历史事件抽取与分类
- 事件触发词标注
- 事件间逻辑关系识别（因果 / 并列 / 顺承）
- 事件时间线构建

### 7. 人物画像 `PofAnalysis.vue`

- 历史人物特征提取
- 实体识别（人物 / 地点 / 官职 / 时间）
- 语义相似度分析
- 共现关系分析

### 8. 新华字典 `XinhuaDict.vue`

- 汉字 / 词语 / 成语 / 歇后语查询
- 精确查询与模糊匹配
- 表格化展示结果

### 9. 图谱搜索 `GraphSearch.vue`

- 全局知识图谱搜索
- Neo4j 图数据库支持
- 关系路径可视化展示

---

## 数据库设计

### MySQL 表结构

#### AncientText 表 —— 古籍文献

| 字段 | 类型 | 说明 |
|------|------|------|
| id | BIGINT | 主键，自增 |
| title | VARCHAR(255) | 文献标题 |
| category | VARCHAR(100) | 分类（历史 / 文学 / 哲学等） |
| sentence_count | INT | 句子总数 |
| raw_path | VARCHAR(255) | 原始文本相对路径 |
| json_path | VARCHAR(255) | JSON 处理结果相对路径 |
| create_time | DATETIME | 创建时间 |
| update_time | DATETIME | 更新时间 |

#### XinhuaWord 表 —— 汉字字典

| 字段 | 类型 | 说明 |
|------|------|------|
| id | BIGINT | 主键 |
| word | VARCHAR(10) | 汉字 |
| pinyin | VARCHAR(50) | 拼音 |
| stroke_count | INT | 笔画数 |
| radical | VARCHAR(10) | 部首 |
| explanation | TEXT | 字义解释 |

#### XinhuaCi 表 —— 词语字典

| 字段 | 类型 | 说明 |
|------|------|------|
| id | BIGINT | 主键 |
| ci | VARCHAR(100) | 词语 |
| explanation | TEXT | 词义解释 |
| example | VARCHAR(255) | 使用例句 |

#### XinhuaIdiom 表 —— 成语字典

| 字段 | 类型 | 说明 |
|------|------|------|
| id | BIGINT | 主键 |
| word | VARCHAR(20) | 成语 |
| pinyin | VARCHAR(100) | 拼音 |
| meaning | TEXT | 成语含义 |
| origin | TEXT | 出处 |
| example | TEXT | 使用例句 |

#### XinhuaXiehouyu 表 —— 歇后语字典

| 字段 | 类型 | 说明 |
|------|------|------|
| id | BIGINT | 主键 |
| riddle | VARCHAR(100) | 谜面 |
| answer | VARCHAR(100) | 谜底 |
| category | VARCHAR(50) | 分类 |

### Neo4j 图数据库

用于存储人物关系网络，支持图谱搜索与关系路径查询。

**节点 (Node)**：
- `Person`：人物节点，属性包含 name / era / title 等
- `Location`：地点节点
- `Office`：官职节点

**关系 (Relationship)**：
- `父子` / `母子` / `兄弟`：家族关系
- `君臣` / `为官`：政治关系
- `出生于` / `葬地`：人物与地点关系
- `任职`：人物与官职关系

### 文件存储结构

系统采用按日期分组的存储策略：

```
data-storage/
├── 2026-08-10/
│   ├── 高祖_20260810_120911.txt      # 原始文本
│   └── 高祖_20260810_120911.json     # 处理结果（句子分割后）
└── cluster-storage/
    └── hash_mapping.json             # 聚类哈希映射
```

### 配置文件

#### application.properties 核心配置

```properties
# 应用信息
spring.application.name=gujihuohua
server.port=8080

# MySQL 数据库
spring.datasource.driver-class-name=com.mysql.cj.jdbc.Driver
spring.datasource.url=jdbc:mysql://localhost:3306/gujihuohua?useUnicode=true&characterEncoding=utf-8&serverTimezone=Asia/Shanghai
spring.datasource.username=root
spring.datasource.password=123456

# 存储配置
app.storage.root-path=./data-storage
```

#### AI 服务配置 (config.py)

```python
DEEPSEEK_API_KEY = "your-api-key-here"
DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"
AGENT_MODEL = "deepseek-v4-flash"
REQUEST_TIMEOUT = 180
```

---

## 工作流程

### 文献处理完整流程

```
1. 上传文献
   用户在 TextProcess 组件上传文件或粘贴文本
   → 系统自动检测文件编码
        ↓
2. 处理分析
   调用 /api/text/process 进行文本处理
   → 自动分割句子，提取文本特征
        ↓
3. 保存归档
   生成 JSON 和 TXT 两种格式文件
   → 按日期存储到 data-storage/
   → 元数据保存到 MySQL AncientText 表
        ↓
4. AI 智能分析
   在 AIUnifiedAnalysis 中选择语料
   → 分步执行 NER → REL → EXE → ERI → 结构化分析
        ↓
5. 结果展示
   人物画像（多维卡片）
   历史事件群像（折叠面板深度分析）
   古籍故事化表达（白话文章回体叙事）
```

### AI 分析流程

```
用户选择语料
    ↓
Step 1: NER 命名实体识别
    → 识别人物 / 地点 / 官职 / 时间
    ↓
Step 2: REL 人物关系抽取
    → 抽取父子 / 君臣 / 为官等关系
    ↓
Step 3: EXE 事件信息抽取
    → 抽取事件类型 / 触发词 / 参与者 / 时空信息
    ↓
Step 4: ERI 事件关系识别
    → 识别因果 / 并列 / 顺承关系
    ↓
Step 5: 结构化分析报告
    ├── 人物画像（身份 / 时代 / 官职 / 性格 / 事迹 / 评价）
    ├── 历史事件群像（分组深度分析 + 事件明细表）
    └── 古籍故事化表达（白话文章回体叙事 + 章节目录）
```

### 系统架构

```
┌─────────────┐     HTTP/Axios     ┌──────────────────────┐
│  Vue3 前端   │ ←────────────────→ │  Spring Boot 后端    │
│  (8080)     │                    │  (8080)              │
└─────────────┘                    └──────────┬───────────┘
       │                                      │
       │  直接调用 AI 服务                     ├──────→ MySQL (文献/字典)
       ↓                                      └──────→ Neo4j (人物图谱)
┌─────────────────────┐
│  Flask AI 服务       │
│  unified-flask(5010)│
│  ├── NER            │
│  ├── REL            │
│  ├── EXE            │
│  ├── ERI            │
│  └── 结构化分析      │
└──────────┬──────────┘
           │
           ↓
    ┌──────────────┐
    │ DeepSeek API │
    └──────────────┘
```

---

## 贡献指南

欢迎提交 Issue 和 Pull Request！请遵循以下规范：

### 提交规范

1. **遵循现有代码风格** —— 前端 ESLint、后端 Alibaba Java Coding Guidelines
2. **提交前充分测试** —— 确保不破坏现有功能
3. **更新相关文档** —— 涉及接口变更时同步更新 README
4. **不要提交敏感信息** —— API Key、密码等必须排除（`config.py` 已被 `.gitignore`）
5. **不要提交大模型文件** —— `.bin / .pth / .pt / .onnx / .safetensors` 等已被忽略

### Commit 信息规范

```
<type>(<scope>): <subject>

type 可选：
  feat     新功能
  fix      修复 Bug
  docs     文档变更
  style    代码格式（不影响功能）
  refactor 重构
  perf     性能优化
  chore    构建/工具变更
```

示例：`feat(ai): 优化 EXE 事件抽取 Prompt，增加 max_tokens 防止截断`

### 分支策略

- `main` —— 前端 + Java 后端 + 项目 README
- `xxx-flask` —— 各 AI 微服务独立分支
- 开发新功能请从对应分支拉取 feature 分支，完成后提 PR

### 开发指南

#### 添加新的分析组件

1. 创建 Vue 组件：`gujihuohua_vue/src/components/NewAnalysis.vue`
2. 在 `App.vue` 中导入并注册
3. 在 `SideMenu.vue` 中添加菜单项
4. Java 后端添加对应的 Controller 和 Service

#### 扩展 AI 分析功能

1. 在 `unified-flask/app.py` 中添加新的分析函数
2. 创建对应的 API 端点
3. 前端 `AIUnifiedAnalysis.vue` 添加新的分析步骤
4. 更新进度展示逻辑（完成一步即更新）

---

## 许可证

本项目基于 **MIT License** 开源，详见 [LICENSE](LICENSE) 文件。

> 任何人可自由使用、复制、修改、合并、发布、分发、再授权或销售本软件，但需在所有副本中包含版权声明与许可声明。

---

## 最后更新

**最后更新时间**：2026 年 8 月

---

## 联系方式

- **邮箱**：pcd1103@163.com
- **GitHub**：https://github.com/1122pcd1122/gujihuouha

如有问题或建议，欢迎通过 Issue 或邮件联系。

---

> 古籍活化，让经典照见未来。

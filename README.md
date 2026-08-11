# 古籍活化系统 (Gujihuohua)

基于大模型的古籍智能分析与活化系统，通过 DeepSeek AI 驱动 NER/REL/EXE/ERI 全链路分析，生成人物画像、历史事件群像和白话文故事化表达。

## 分支说明

| 分支 | 内容 | 端口 |
|------|------|------|
| **main** | 前端 Vue3 + Java Spring Boot 后端 | 8080 |
| **ner-flask** | 命名实体识别服务 (NER) | 5001 |
| **rel-flask** | 人物关系抽取服务 (REL) | 5002 |
| **exe-flask** | 事件信息抽取服务 (EXE) | 5003 |
| **eri-flask** | 事件关系识别服务 (ERI) | 5004 |
| **pof-flask** | 人物画像服务 (POF) | 5006 |
| **story-flask** | 古籍故事化表达服务 | 5007 |
| **scenery-flask** | 时空聚类服务 | 5005 |
| **his-flask** | 历史事件群像服务 | 5008 |
| **unified-flask** | AI 统一分析服务 (DeepSeek) | 5010 |

## 核心功能

- **AI 智能分析** - DeepSeek 大模型驱动 NER/REL/EXE/ERI 全链路分析
  - NER：识别人物、地点、官职、时间等命名实体
  - REL：抽取人物关系（父子、君臣、为官等）
  - EXE：抽取事件及类型、触发词、参与者、时间地点
  - ERI：识别事件间逻辑关系（因果、并列、顺承）
- **人物画像** - 身份、时代、籍贯、官职、性格、事迹、综合评价
- **历史事件群像** - 按事件类型分组深度分析，含时代背景、核心角色、演变过程
- **古籍故事化表达** - 将古文改编为白话文章回体叙事
- **文本处理** - 文件上传、编码检测、句子分割
- **文献库管理** - CRUD 操作、元数据管理
- **新华字典查询** - 汉字/词语/成语/歇后语

## 技术栈

- **前端**: Vue3 + Element Plus + ECharts + Axios
- **Java 后端**: Spring Boot 2.7 + MyBatis-Plus + MySQL + Neo4j
- **AI 服务**: Python Flask + DeepSeek API
- **Java**: 17+
- **Node.js**: 16+

## 快速开始

### 一键启动

```bash
# 双击 start.bat 即可启动前端(8080) + AI统一分析服务(5010)
start.bat
```

### 手动启动

#### 前端

```bash
cd gujihuouha-main-main/gujihuohua_vue
npm install
npm run serve
# 访问 http://localhost:8080
```

#### Java 后端

```bash
cd gujihuouha-main-main
mvnw.cmd spring-boot:run
```

#### AI 统一分析服务

```bash
cd gujihuouha-main-unified-flask
copy config.example.py config.py
# 编辑 config.py 填入 DeepSeek API Key
python app.py
# 服务运行在 http://localhost:5010
```

## 配置说明

AI 统一分析服务需要 DeepSeek API Key：

1. 复制 `config.example.py` 为 `config.py`
2. 填入 `DEEPSEEK_API_KEY`
3. `config.py` 已被 .gitignore 排除，不会上传 Git

## 许可证

MIT License

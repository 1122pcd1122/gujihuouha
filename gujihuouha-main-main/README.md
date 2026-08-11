# 古籍活化系统 - 前端 + Java后端

## 项目结构

```
gujihuouha-main-main/
├── gujihuohua_vue/          # Vue3 前端
│   ├── src/components/
│   │   ├── AIUnifiedAnalysis.vue   # AI智能分析（核心模块）
│   │   ├── TextProcess.vue          # 文本处理
│   │   ├── TextLibrary.vue          # 文献库管理
│   │   ├── NerAnalysis.vue          # NER分析
│   │   ├── RelAnalysis.vue          # 关系分析
│   │   ├── ExeAnalysis.vue          # 事件抽取
│   │   ├── EriAnalysis.vue          # 事件关系识别
│   │   ├── PofAnalysis.vue          # 人物画像
│   │   └── ...
│   ├── package.json
│   └── vue.config.js
├── src/main/java/            # Spring Boot 后端
│   └── com/example/gujihuohua/
│       ├── controller/       # API 控制器
│       ├── service/          # 业务逻辑
│       ├── entity/           # 数据实体
│       ├── mapper/           # MyBatis 映射器
│       └── config/           # 配置类
├── src/main/resources/
│   ├── application.properties
│   ├── rawData/              # 字典数据
│   └── sql_file/             # SQL 脚本
├── data-storage/             # 文献存储
├── pom.xml
└── mvnw.cmd
```

## 技术栈

- **前端**: Vue3 + Element Plus 2.11 + ECharts 6.0 + Axios
- **后端**: Spring Boot 2.7 + MyBatis-Plus 3.5 + MySQL 8.2 + Neo4j
- **Java**: 17+

## 启动

### 前端

```bash
cd gujihuohua_vue
npm install
npm run serve
# http://localhost:8080
```

### 后端

```bash
mvnw.cmd spring-boot:run
```

### 数据库配置

修改 `src/main/resources/application.properties`：

```properties
spring.datasource.url=jdbc:mysql://localhost:3306/gujihuohua
spring.datasource.username=root
spring.datasource.password=123456
```

## AI 智能分析模块

AIUnifiedAnalysis.vue 是核心模块，调用 unified-flask 服务(端口5010)：

1. **NER** - 命名实体识别（人物/地点/官职/时间）
2. **REL** - 人物关系抽取（父子/君臣/为官等）
3. **EXE** - 事件信息抽取（类型/触发词/参与者）
4. **ERI** - 事件关系识别（因果/并列/顺承）
5. **结构化分析** - 人物画像 + 历史事件群像 + 古籍故事化表达

分析过程分步展示，完成一步即更新进度。

## 其他 Flask 服务分支

| 分支 | 服务 | 端口 |
|------|------|------|
| ner-flask | NER 服务 | 5001 |
| rel-flask | REL 服务 | 5002 |
| exe-flask | EXE 服务 | 5003 |
| eri-flask | ERI 服务 | 5004 |
| pof-flask | POF 服务 | 5006 |
| story-flask | 故事化表达 | 5007 |
| scenery-flask | 时空聚类 | 5005 |
| his-flask | 历史事件群像 | 5008 |
| unified-flask | AI 统一分析 | 5010 |

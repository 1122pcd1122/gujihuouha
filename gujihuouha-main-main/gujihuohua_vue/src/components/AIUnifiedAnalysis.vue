<template>
  <div class="ai-analysis-container fade-in">
    <!-- 顶部操作栏 -->
    <div class="header-section">
      <div class="title-group">
        <h2 class="gufeng-title">AI智能分析</h2>
        <span class="sub-title">NER → REL → EXE → ERI → 结构化分析</span>
      </div>
      <div class="header-actions">
        <div class="current-corpus" v-if="selectedCorpus">
          当前案卷：<span class="highlight">《{{ selectedCorpus.title }}》</span>
        </div>
        <div class="header-info" v-if="analysisResult && !analyzing">
          <el-tag type="success" effect="dark">分析完成</el-tag>
          <span class="time-cost">耗时 {{ analysisResult.processing_time }}</span>
        </div>
        <el-button type="primary" class="gufeng-btn" @click="openCorpusDialog">
          <el-icon style="margin-right: 5px"><Document /></el-icon>
          {{ selectedCorpus ? '更换案卷' : '调取案卷' }}
        </el-button>
        <el-button
          v-if="selectedCorpus || inputText"
          type="warning"
          class="gufeng-btn action-btn"
          @click="startAnalysis"
          :loading="analyzing"
        >
          <el-icon style="margin-right: 5px"><MagicStick /></el-icon> AI智能分析
        </el-button>
      </div>
    </div>

    <!-- 分析进度展示 -->
    <div class="analysis-progress-box" v-if="analyzing">
      <div class="progress-header">
        <div class="progress-title">
          <span class="pulse-dot"></span>
          AI智能分析中...
        </div>
        <div class="progress-percent">{{ progressPercent }}%</div>
      </div>
      <div class="pipeline-flow">
        <div 
          v-for="(step, idx) in pipelineSteps" 
          :key="idx" 
          class="flow-node"
          :class="{ 
            active: getStepStatus(idx) === 'running',
            completed: getStepStatus(idx) === 'completed',
            pending: getStepStatus(idx) === 'pending'
          }"
        >
          <div class="node-icon">
            <span v-if="getStepStatus(idx) === 'completed'" class="icon-check">✓</span>
            <el-icon v-else-if="getStepStatus(idx) === 'running'" class="icon-loading"><Loading /></el-icon>
            <span v-else class="icon-num">{{ idx + 1 }}</span>
          </div>
          <div class="node-label">{{ step }}</div>
          <div v-if="idx < pipelineSteps.length - 1" class="node-connector"></div>
        </div>
      </div>
      <div class="progress-detail">{{ progressText }}</div>
    </div>

    <div class="main-layout">
      <!-- 左侧：原文+流程 -->
      <div class="input-panel">
        <el-card class="input-card" v-if="selectedCorpus">
          <template #header>
            <div class="card-header">
              <span class="card-title">📜 当前案卷原文</span>
            </div>
          </template>
          <div class="source-text-preview custom-scrollbar">{{ inputText }}</div>
          <div class="text-count-bar">共 {{ inputText.length }} 字</div>
        </el-card>

        <el-card v-if="!selectedCorpus" class="input-card">
          <template #header>
            <div class="card-header">
              <span class="card-title">✏️ 自定义文本</span>
              <el-button link type="primary" @click="fillExample">填入示例</el-button>
            </div>
          </template>
          <el-input
            v-model="inputText"
            type="textarea"
            :rows="8"
            placeholder="点击上方「调取案卷」选择语料，或手动输入古籍文本进行AI分析..."
            class="ancient-textarea"
          />
          <div class="action-bar">
            <span class="text-count">{{ inputText.length }} 字</span>
          </div>
        </el-card>

        <!-- 分析流程展示 -->
        <el-card v-if="analysisSteps.length > 0" class="process-card">
          <template #header>
            <div class="card-header">
              <span class="card-title">🔄 分析流程</span>
            </div>
          </template>
          <div class="process-steps">
            <div
              v-for="step in analysisSteps"
              :key="step.step"
              class="process-step"
              :class="step.status"
            >
              <div class="step-indicator">
                <div v-if="step.status === 'completed'" class="indicator completed">✓</div>
                <div v-else-if="step.status === 'running'" class="indicator running">
                  <el-icon class="spin-icon"><Loading /></el-icon>
                </div>
                <div v-else-if="step.status === 'failed'" class="indicator failed">✗</div>
                <div v-else-if="step.status === 'skipped'" class="indicator skipped">⊘</div>
                <div v-else class="indicator pending">{{ step.step }}</div>
              </div>
              <div class="step-content">
                <div class="step-name">{{ step.name }}</div>
                <div class="step-detail">{{ step.detail }}</div>
                <div class="step-time" v-if="step.duration && step.duration !== '0s'">{{ step.duration }}</div>
              </div>
            </div>
          </div>
        </el-card>
      </div>

      <!-- 右侧：结果展示 -->
      <div class="result-panel custom-scrollbar" v-loading="analyzing">
        <div v-if="!analysisResult" class="empty-result">
          <el-icon class="big-icon"><DataAnalysis /></el-icon>
          <p>点击"调取案卷"选择语料，然后启动"AI智能分析"</p>
          <div class="pipeline-intro">
            <div class="pipeline-step"><span class="step-num">1</span> 文本预处理</div>
            <div class="pipeline-arrow">→</div>
            <div class="pipeline-step"><span class="step-num">2</span> 命名体识别</div>
            <div class="pipeline-arrow">→</div>
            <div class="pipeline-step"><span class="step-num">3</span> 人物关系抽取</div>
            <div class="pipeline-arrow">→</div>
            <div class="pipeline-step"><span class="step-num">4</span> 事件信息抽取</div>
            <div class="pipeline-arrow">→</div>
            <div class="pipeline-step"><span class="step-num">5</span> 事件关系识别</div>
            <div class="pipeline-arrow">→</div>
            <div class="pipeline-step highlight"><span class="step-num">6</span> 结构化分析</div>
          </div>
        </div>

        <div v-else class="result-content fade-in">
          <!-- 四模块结果 -->
          <el-tabs v-model="activeTab" type="border-card" class="result-tabs">
            <!-- 人物画像 -->
            <el-tab-pane label="人物画像" name="person">
              <div class="tab-content">
                <div class="stats-row">
                  <div class="stat-card">
                    <span class="stat-num">{{ analysisResult.person_profile?.total_persons || 0 }}</span>
                    <span class="stat-label">识别人物</span>
                  </div>
                </div>
                <div class="person-list">
                  <el-card v-for="profile in analysisResult.person_profile?.profiles || []" :key="profile.name" class="person-card" shadow="hover">
                    <div class="person-header">
                      <span class="person-name">{{ profile.name }}</span>
                      <el-tag size="small" type="primary" effect="dark" v-if="profile.identity && profile.identity !== '待考'">{{ profile.identity }}</el-tag>
                      <el-tag size="small" type="info">提及 {{ profile.mentioned_count }} 次</el-tag>
                      <el-tag size="small" type="success">互动 {{ profile.interaction_count || 0 }} 次</el-tag>
                      <el-tag size="small" type="warning">{{ profile.relations_count }} 条关系</el-tag>
                    </div>
                    <div class="person-meta">
                      <div class="meta-item" v-if="profile.era && profile.era !== '待考'">
                        <span class="meta-label">🕰 时代：</span>
                        <span class="meta-value">{{ profile.era }}</span>
                      </div>
                      <div class="meta-item" v-if="profile.native_place && profile.native_place !== '待考'">
                        <span class="meta-label">📍 籍贯：</span>
                        <span class="meta-value">{{ profile.native_place }}</span>
                      </div>
                      <div class="meta-item" v-if="profile.official_positions && profile.official_positions.length">
                        <span class="meta-label">🏛 官职：</span>
                        <div class="tag-list">
                          <el-tag v-for="(of, oi) in profile.official_positions" :key="oi" size="small" type="purple" effect="plain">{{ of }}</el-tag>
                        </div>
                      </div>
                      <div class="meta-item" v-if="profile.personality && profile.personality.length">
                        <span class="meta-label">🎭 性格：</span>
                        <div class="tag-list">
                          <el-tag v-for="(p, pi) in profile.personality" :key="pi" size="small" effect="plain">{{ p }}</el-tag>
                        </div>
                      </div>
                    </div>
                    <div class="person-section" v-if="profile.key_events && profile.key_events.length">
                      <div class="ps-title">📜 重要事迹</div>
                      <ul class="ps-list">
                        <li v-for="(ke, ki) in profile.key_events" :key="ki" class="ps-item">{{ ke }}</li>
                      </ul>
                    </div>
                    <div class="person-section" v-if="profile.summary">
                      <div class="ps-title">📝 综合评价</div>
                      <div class="ps-summary">{{ profile.summary }}</div>
                    </div>
                    <div class="person-section">
                      <div class="ps-title">🔗 人物关系</div>
                      <div class="person-relations" v-if="profile.relations?.length">
                        <div v-for="(rel, i) in profile.relations" :key="i" class="relation-item">
                          <span class="rel-arrow">{{ rel.direction === 'outgoing' ? '→' : '←' }}</span>
                          <span class="rel-target">{{ rel.target || rel.source }}</span>
                          <el-tag size="small" effect="plain">{{ rel.relation }}</el-tag>
                        </div>
                      </div>
                      <div v-else class="empty-text">暂无关系数据</div>
                    </div>
                  </el-card>
                </div>
              </div>
            </el-tab-pane>

            <!-- 历史事件群像 -->
            <el-tab-pane label="历史事件群像" name="events">
              <div class="tab-content">
                <div class="stats-row">
                  <div class="stat-card">
                    <span class="stat-num">{{ analysisResult.historical_event_portrait?.total_events || 0 }}</span>
                    <span class="stat-label">事件总数</span>
                  </div>
                  <div class="stat-card">
                    <span class="stat-num">{{ analysisResult.historical_event_portrait?.causal_chains?.length || 0 }}</span>
                    <span class="stat-label">因果链</span>
                  </div>
                  <div class="stat-card">
                    <span class="stat-num">{{ analysisResult.historical_event_portrait?.event_relations?.length || 0 }}</span>
                    <span class="stat-label">事件关系</span>
                  </div>
                </div>

                <!-- 结构化深度分析 -->
                <div v-if="analysisResult.historical_event_portrait?.enriched_analysis && Object.keys(analysisResult.historical_event_portrait.enriched_analysis).length" class="section-block">
                  <div class="section-title">📚 事件类型深度分析</div>
                  <el-collapse v-model="eventActiveNames">
                    <el-collapse-item v-for="(ana, evtType) in analysisResult.historical_event_portrait.enriched_analysis" :key="evtType" :name="evtType">
                      <template #title>
                        <span class="collapse-title">
                          <el-tag size="small" effect="dark" type="warning">{{ evtType }}</el-tag>
                          <span class="sub-count">(含 {{ (analysisResult.historical_event_portrait.event_type_groups && analysisResult.historical_event_portrait.event_type_groups[evtType]) ? analysisResult.historical_event_portrait.event_type_groups[evtType].length : 0 }} 个事件)</span>
                        </span>
                      </template>
                      <div class="enrich-block">
                        <div class="enrich-row" v-if="ana.background">
                          <span class="enrich-label">🌍 时代背景：</span>
                          <span class="enrich-text">{{ ana.background }}</span>
                        </div>
                        <div class="enrich-row" v-if="ana.key_roles && ana.key_roles.length">
                          <span class="enrich-label">🎬 核心角色：</span>
                          <div class="enrich-list">
                            <div v-for="(kr, kri) in ana.key_roles" :key="kri" class="role-item">{{ kr }}</div>
                          </div>
                        </div>
                        <div class="enrich-row" v-if="ana.evolution">
                          <span class="enrich-label">🔄 演变过程：</span>
                          <span class="enrich-text">{{ ana.evolution }}</span>
                        </div>
                        <div class="enrich-row" v-if="ana.impact">
                          <span class="enrich-label">💡 历史影响：</span>
                          <span class="enrich-text">{{ ana.impact }}</span>
                        </div>
                        <div class="enrich-row" v-if="ana.representative_events && ana.representative_events.length">
                          <span class="enrich-label">🗂 代表事件：</span>
                          <ul class="enrich-ul">
                            <li v-for="(re, ri) in ana.representative_events" :key="ri">{{ re }}</li>
                          </ul>
                        </div>
                      </div>
                    </el-collapse-item>
                  </el-collapse>
                </div>

                <div class="section-title">🔗 因果演化链</div>
                <div v-if="analysisResult.historical_event_portrait?.causal_chains?.length" class="chains-container">
                  <div v-for="(chain, i) in analysisResult.historical_event_portrait.causal_chains" :key="i" class="chain-item">
                    <span class="chain-node">{{ chain.head }}</span>
                    <span class="chain-arrow">→</span>
                    <span class="chain-node">{{ chain.tail }}</span>
                    <el-tag size="small" type="danger">{{ chain.head_type }} → {{ chain.tail_type }}</el-tag>
                  </div>
                </div>
                <div v-else class="empty-text">未发现因果关系链</div>

                <div class="section-title">📊 事件类型分布</div>
                <div class="type-stats">
                  <div v-for="(count, type) in analysisResult.historical_event_portrait?.event_types || {}" :key="type" class="type-bar">
                    <span class="type-name">{{ type }}</span>
                    <el-progress :percentage="Math.min((count / (analysisResult.historical_event_portrait?.total_events || 1)) * 100, 100)" :stroke-width="15" :text-inside="true" />
                    <span class="type-count">×{{ count }}</span>
                  </div>
                </div>

                <div class="section-title">📋 事件明细清单</div>
                <el-table :data="analysisResult.historical_event_portrait?.detailed_events || []" stripe style="width: 100%" max-height="260">
                  <el-table-column prop="index" label="序号" width="60" align="center" />
                  <el-table-column label="类型" width="120">
                    <template #default="scope"><el-tag size="small" type="warning">{{ scope.row.event_type }}</el-tag></template>
                  </el-table-column>
                  <el-table-column prop="trigger" label="触发词" width="150" show-overflow-tooltip />
                  <el-table-column prop="summary" label="事件概要" min-width="200" show-overflow-tooltip />
                </el-table>

                <div class="section-title">🔀 事件关系图</div>
                <el-table :data="analysisResult.historical_event_portrait?.event_relations || []" stripe style="width: 100%" max-height="250">
                  <el-table-column prop="head" label="头事件" width="150" show-overflow-tooltip />
                  <el-table-column label="关系" width="80" align="center">
                    <template #default="scope">
                      <el-tag :type="scope.row.relation === '因果' ? 'danger' : scope.row.relation === '顺承' ? 'success' : 'info'" size="small">{{ scope.row.relation }}</el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="tail" label="尾事件" width="150" show-overflow-tooltip />
                  <el-table-column prop="head_type" label="头类型" width="120" />
                  <el-table-column prop="tail_type" label="尾类型" width="120" />
                </el-table>
              </div>
            </el-tab-pane>

            <!-- 古籍故事表达 -->
            <el-tab-pane label="古籍故事表达" name="graph">
              <div class="tab-content">
                <div class="stats-row">
                  <div class="stat-card">
                    <span class="stat-num">{{ analysisResult.story_expression?.stats?.Person || 0 }}</span>
                    <span class="stat-label">故事人物</span>
                  </div>
                  <div class="stat-card">
                    <span class="stat-num">{{ analysisResult.story_expression?.story_chapters?.length || 0 }}</span>
                    <span class="stat-label">章节数</span>
                  </div>
                  <div class="stat-card">
                    <span class="stat-num">{{ ((analysisResult.story_expression?.story_narrative?.length || 0) / 1000).toFixed(1) }}k</span>
                    <span class="stat-label">总字数</span>
                  </div>
                  <div class="stat-card">
                    <span class="stat-num">{{ analysisResult.story_expression?.stats?.Location || 0 }}</span>
                    <span class="stat-label">涉及地点</span>
                  </div>
                </div>

                <!-- 故事化叙事文本（主体） -->
                <div class="story-block" v-if="analysisResult.story_expression?.story_narrative">
                  <div class="story-title-block">
                    <div class="story-main-title">📖 {{ analysisResult.story_expression.story_title || '古籍白话故事' }}</div>
                  </div>
                  <div class="story-content-block custom-scrollbar">
                    <pre class="story-text">{{ analysisResult.story_expression.story_narrative }}</pre>
                  </div>
                </div>

                <!-- 章节化展示（若有） -->
                <div class="story-block" v-if="analysisResult.story_expression?.story_chapters && analysisResult.story_expression.story_chapters.length">
                  <div class="section-title">📚 章节一览</div>
                  <div class="chapters-grid">
                    <div v-for="(ch, chi) in analysisResult.story_expression.story_chapters" :key="chi" class="chapter-card">
                      <div class="chapter-header">第{{ chi + 1 }}章 · {{ ch.chapter_title }}</div>
                      <div class="chapter-body">{{ ch.content }}</div>
                    </div>
                  </div>
                </div>
              </div>
            </el-tab-pane>
          </el-tabs>
        </div>
      </div>
    </div>

    <!-- 调取案卷对话框 -->
    <el-dialog
      v-model="dialogVisible"
      title="选取古籍语料"
      width="800px"
      class="ancient-dialog"
      align-center
      :before-close="handleDialogClose"
    >
      <template #header="{ close, titleId, titleClass }">
        <div class="my-header">
          <span :id="titleId" :class="titleClass">选取古籍语料</span>
          <el-icon class="close-btn" @click="close"><Close /></el-icon>
        </div>
      </template>

      <div class="dialog-content">
        <div class="table-wrapper">
          <el-table
              :data="corpusList"
              v-loading="corpusLoading"
              style="width: 100%"
              height="400px"
              highlight-current-row
              @row-click="onRowClick"
              @row-dblclick="confirmSelect"
              :header-cell-style="{background:'rgba(205,171,132,0.1)', color:'#5e482d', fontWeight:'bold'}"
          >
            <el-table-column prop="title" label="篇名" min-width="200">
              <template #default="scope">
                <span class="book-title">《{{ scope.row.title }}》</span>
              </template>
            </el-table-column>

            <el-table-column prop="date" label="入库时间" width="150" align="center" />
            <el-table-column prop="char_count" label="字数" width="100" align="center" />

            <el-table-column prop="preview" label="预览" min-width="200" show-overflow-tooltip />

            <el-table-column width="100" align="center" label="操作">
              <template #default="scope">
                <el-button
                    v-if="tempSelectedRow && tempSelectedRow.title === scope.row.title"
                    type="primary"
                    size="small"
                    link
                    class="row-btn-active"
                >
                  已选中
                </el-button>
                <el-button
                    v-else
                    link
                    size="small"
                    class="row-btn"
                >
                  选取
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <div class="selected-tip">
            <span v-if="tempSelectedRow">
              已选择：<span class="highlight">《{{ tempSelectedRow.title }}》</span>
            </span>
            <span v-else class="placeholder">请点击列表选择一份语料</span>
          </div>
          <div class="footer-btns">
            <el-button @click="handleDialogClose">取 消</el-button>
            <el-button type="primary" class="gufeng-btn" @click="confirmSelect" :disabled="!tempSelectedRow">
              确 定 导 入
            </el-button>
          </div>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { MagicStick, DataAnalysis, Loading, Document, Close } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'

const API_BASE = 'http://localhost:5010'

// 状态
const dialogVisible = ref(false)
const corpusList = ref([])
const corpusLoading = ref(false)
const selectedCorpus = ref(null)
const tempSelectedRow = ref(null)
const inputText = ref('')
const analyzing = ref(false)
const analysisResult = ref(null)
const analysisSteps = ref([])
const activeTab = ref('person')
const progressPercent = ref(0)
const progressText = ref('')
const eventActiveNames = ref([])

// 分析流水线步骤名称
const pipelineSteps = [
  '文本预处理',
  '命名体识别',
  '人物关系抽取',
  '事件信息抽取',
  '事件关系识别',
  '结构化分析'
]

// 获取步骤状态
const getStepStatus = (idx) => {
  const steps = analysisSteps.value
  if (steps.length === 0) return 'pending'
  const step = steps[idx]
  if (!step) return 'pending'
  return step.status
}

// 加载语料库
const loadCorpusList = async () => {
  corpusLoading.value = true
  try {
    const res = await axios.get(`${API_BASE}/api/corpus/list`)
    if (res.data.status === 'success') {
      corpusList.value = res.data.data.map(item => ({
        ...item,
        id: item.title,
        category: '古籍',
        sentenceCount: Math.floor(item.char_count / 20) || 1
      }))
    }
  } catch (e) {
    ElMessage.error('加载语料库失败')
  } finally {
    corpusLoading.value = false
  }
}

// 行点击（单选）
const onRowClick = (row) => {
  tempSelectedRow.value = row
}

// 确认选择
const confirmSelect = () => {
  if (!tempSelectedRow.value) {
    ElMessage.warning('请先选择一份语料')
    return
  }
  selectedCorpus.value = tempSelectedRow.value
  inputText.value = tempSelectedRow.value.preview || ''
  analysisResult.value = null
  analysisSteps.value = []
  dialogVisible.value = false
  ElMessage.success(`已选择: ${tempSelectedRow.value.title}`)
}

// 关闭对话框
const handleDialogClose = () => {
  tempSelectedRow.value = null
  dialogVisible.value = false
}

const fillExample = () => {
  inputText.value = '高祖，沛丰邑中阳里人，姓刘氏，字季。父曰太公，母曰刘媪。其先刘媪尝息大泽之陂，梦与神遇。是时雷电晦冥，太公往视，则见蛟龙於其上。已而有身，遂产高祖。高祖为人，隆准而龙颜，美须髯，左股有七十二黑子。'
  selectedCorpus.value = null
}

const startAnalysis = async () => {
  if (!inputText.value.trim()) {
    ElMessage.warning('请输入文本或调取案卷')
    return
  }

  analyzing.value = true
  analysisResult.value = null
  analysisSteps.value = []
  progressPercent.value = 5
  progressText.value = '正在初始化...'

  // 准备文本
  let text = inputText.value
  if (selectedCorpus.value) {
    // 加载完整语料内容
    try {
      const detailRes = await axios.post(`${API_BASE}/api/corpus/detail`, {
        title: selectedCorpus.value.title
      })
      if (detailRes.data.status === 'success' && detailRes.data.data?.content) {
        text = detailRes.data.data.content
        inputText.value = text
        const maxLen = 3000
        if (text.length > maxLen) text = text.substring(0, maxLen)
      }
    } catch (e) {
      console.warn('加载语料详情失败，使用预览文本:', e)
    }
  }

  // 初始化步骤
  const initSteps = (steps) => { analysisSteps.value = steps }

  try {
    // ===== Step 0: 文本预处理 =====
    progressPercent.value = 10
    progressText.value = '文本预处理完成'
    initSteps([
      { step: 0, name: '文本预处理', status: 'completed', detail: `文本长度 ${text.length} 字符`, duration: '0s' },
      { step: 1, name: '命名体识别 (NER)', status: 'running', detail: '正在分析...', duration: '' },
      { step: 2, name: '人物关系抽取 (REL)', status: 'pending', detail: '等待中...', duration: '' },
      { step: 3, name: '事件信息抽取 (EXE)', status: 'pending', detail: '等待中...', duration: '' },
      { step: 4, name: '事件关系识别 (ERI)', status: 'pending', detail: '等待中...', duration: '' },
      { step: 5, name: '生成结构化分析', status: 'pending', detail: '等待中...', duration: '' }
    ])

    // ===== Step 1: NER =====
    progressPercent.value = 20
    progressText.value = '正在进行命名体识别...'
    const nerRes = await axios.post(`${API_BASE}/api/ner/predict`, { text }, { timeout: 120000 })
    const entities = nerRes.data.ner_result || {}
    const nerStep = analysisSteps.value
    nerStep[1] = { step: 1, name: '命名体识别 (NER)', status: 'completed', detail: nerRes.data.detail || '完成', duration: nerRes.data.processing_time || '' }
    initSteps([...nerStep])
    nerStep[2].status = 'running'
    initSteps([...nerStep])

    // ===== Step 2: REL =====
    progressPercent.value = 40
    progressText.value = '正在进行人物关系抽取...'
    const relRes = await axios.post(`${API_BASE}/api/rel/predict`, { text, entities }, { timeout: 120000 })
    const relations = relRes.data.relations || []
    const relStep = analysisSteps.value
    relStep[2] = { step: 2, name: '人物关系抽取 (REL)', status: 'completed', detail: relRes.data.detail || '完成', duration: relRes.data.processing_time || '' }
    initSteps([...relStep])
    relStep[3].status = 'running'
    initSteps([...relStep])

    // ===== Step 3: EXE =====
    progressPercent.value = 60
    progressText.value = '正在进行事件信息抽取...'
    const exeRes = await axios.post(`${API_BASE}/api/exe/predict`, { text }, { timeout: 120000 })
    const events = exeRes.data.event_list || []
    const exeStep = analysisSteps.value
    exeStep[3] = { step: 3, name: '事件信息抽取 (EXE)', status: 'completed', detail: exeRes.data.detail || '完成', duration: exeRes.data.processing_time || '' }
    initSteps([...exeStep])
    exeStep[4].status = 'running'
    initSteps([...exeStep])

    // ===== Step 4: ERI =====
    progressPercent.value = 80
    progressText.value = '正在进行事件关系识别...'
    const eriRes = await axios.post(`${API_BASE}/api/eri/predict`, { text, events }, { timeout: 120000 })
    const eventRelations = eriRes.data.relations || []
    const eriStep = analysisSteps.value
    eriStep[4] = { step: 4, name: '事件关系识别 (ERI)', status: 'completed', detail: eriRes.data.detail || '完成', duration: eriRes.data.processing_time || '' }
    initSteps([...eriStep])
    eriStep[5].status = 'running'
    initSteps([...eriStep])

    // ===== Step 5: 生成结构化分析 =====
    progressPercent.value = 90
    progressText.value = '正在生成结构化分析结果（人物画像/事件群像/故事表达）...'
    const reportRes = await axios.post(`${API_BASE}/api/generate-report`, {
      text, entities, relations, events, event_relations: eventRelations
    }, { timeout: 300000 })
    const finalStep = analysisSteps.value
    finalStep[5] = { step: 5, name: '生成结构化分析', status: 'completed', detail: reportRes.data.detail || '完成', duration: reportRes.data.processing_time || '' }
    initSteps([...finalStep])

    // 组装最终结果
    analysisResult.value = {
      status: 'success',
      text: text,
      steps: analysisSteps.value,
      processing_time: '完成',
      ner_result: entities,
      rel_result: relations,
      exe_result: events,
      eri_result: eventRelations,
      person_profile: reportRes.data.person_profile,
      historical_event_portrait: reportRes.data.historical_event_portrait,
      story_expression: reportRes.data.story_expression
    }

    progressPercent.value = 100
    progressText.value = '全部分析完成！'
    ElMessage.success('AI智能分析完成！')
  } catch (e) {
    // 标记当前运行步骤为失败
    const failSteps = analysisSteps.value
    for (let i = 0; i < failSteps.length; i++) {
      if (failSteps[i].status === 'running') {
        failSteps[i].status = 'failed'
        failSteps[i].detail = '请求失败'
        break
      }
    }
    initSteps([...failSteps])
    ElMessage.error('分析请求失败: ' + (e.response?.data?.message || e.message))
  } finally {
    analyzing.value = false
  }
}

onMounted(() => {})

// 点击调取案卷时加载语料库
const openCorpusDialog = async () => {
  dialogVisible.value = true
  if (corpusList.value.length === 0) {
    await loadCorpusList()
  }
}
</script>

<style scoped>
.ai-analysis-container {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: #fcf9f2;
}

.header-section {
  padding: 15px 20px;
  border-bottom: 2px solid #e6dcc8;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-shrink: 0;
  background: linear-gradient(180deg, #fdf8f0 0%, #fcf9f2 100%);
}

.title-group { display: flex; flex-direction: column; }
.gufeng-title { color: #5e482d; margin: 0; font-size: 24px; font-weight: bold; border-left: 4px solid #8e3e3e; padding-left: 15px; }
.sub-title { font-size: 12px; color: #999; letter-spacing: 1px; margin-top: 5px; }

.header-actions { display: flex; gap: 15px; align-items: center; }
.current-corpus { color: #5e482d; font-size: 14px; }
.highlight { color: #8e3e3e; font-weight: bold; }
.header-info { display: flex; gap: 10px; align-items: center; }
.time-cost { font-size: 14px; color: #666; }

.gufeng-btn {
  background: #8e3e3e;
  border-color: #8e3e3e;
  font-family: KaiTi;
  letter-spacing: 1px;
}
.gufeng-btn:hover {
  background: #a85050;
  border-color: #a85050;
}
.action-btn {
  background: #b8860b;
  border-color: #b8860b;
}
.action-btn:hover {
  background: #d4a017;
  border-color: #d4a017;
}

.analysis-progress-box {
  padding: 15px 20px;
  background: linear-gradient(135deg, #fdf8f0 0%, #f5ebd9 100%);
  border-bottom: 2px solid #d4a574;
  position: relative;
  overflow: hidden;
}

.analysis-progress-box::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0; bottom: 0;
  background: linear-gradient(90deg, transparent, rgba(139, 62, 62, 0.05), transparent);
  animation: shimmer 2s infinite;
}

@keyframes shimmer {
  0% { transform: translateX(-100%); }
  100% { transform: translateX(100%); }
}

.progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.progress-title {
  font-size: 16px;
  font-weight: bold;
  color: #8e3e3e;
  display: flex;
  align-items: center;
  gap: 8px;
}

.pulse-dot {
  width: 10px;
  height: 10px;
  background: #8e3e3e;
  border-radius: 50%;
  animation: pulse 1.5s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.5; transform: scale(1.3); }
}

.progress-percent {
  font-size: 24px;
  font-weight: bold;
  color: #b8860b;
  font-family: Georgia, serif;
}

.pipeline-flow {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: 10px 0;
  overflow-x: auto;
}

.flow-node {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  min-width: 80px;
  position: relative;
}

.node-icon {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #e6dcc8;
  color: #999;
  font-weight: bold;
  font-size: 14px;
  transition: all 0.3s ease;
  position: relative;
  z-index: 2;
}

.flow-node.active .node-icon {
  background: linear-gradient(135deg, #8e3e3e, #a85050);
  color: #fff;
  box-shadow: 0 0 15px rgba(142, 62, 62, 0.5);
  animation: activeGlow 1s ease-in-out infinite;
}

@keyframes activeGlow {
  0%, 100% { box-shadow: 0 0 15px rgba(142, 62, 62, 0.5); }
  50% { box-shadow: 0 0 25px rgba(142, 62, 62, 0.8); }
}

.flow-node.completed .node-icon {
  background: linear-gradient(135deg, #67c23a, #85ce61);
  color: #fff;
  box-shadow: 0 2px 8px rgba(103, 194, 58, 0.3);
}

.icon-check { font-size: 18px; }
.icon-loading { font-size: 16px; animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

.node-label {
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
  text-align: center;
  white-space: nowrap;
  transition: color 0.3s ease;
}

.flow-node.active .node-label {
  color: #8e3e3e;
  font-weight: bold;
}

.flow-node.completed .node-label {
  color: #67c23a;
}

.node-connector {
  position: absolute;
  top: 18px;
  left: calc(50% + 18px);
  right: calc(-50% + 18px);
  height: 2px;
  background: #e6dcc8;
  z-index: 1;
}

.flow-node.completed .node-connector {
  background: linear-gradient(90deg, #67c23a, #85ce61);
}

.progress-detail {
  text-align: center;
  font-size: 13px;
  color: #5e482d;
  margin-top: 10px;
  padding: 8px 15px;
  background: rgba(255, 255, 255, 0.6);
  border-radius: 20px;
  display: inline-block;
  width: fit-content;
  margin-left: auto;
  margin-right: auto;
  display: block;
  max-width: 90%;
}

.progress-detail::before {
  content: '⚙️ ';
}

.main-layout {
  flex: 1;
  display: flex;
  overflow: hidden;
  gap: 15px;
  padding: 15px;
}

.input-panel {
  width: 360px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.input-card { border: 1px solid #e6dcc8; background: #fffdf6; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.card-title { font-weight: bold; color: #5e482d; font-family: KaiTi; font-size: 16px; }

.source-text-preview {
  max-height: 200px;
  overflow-y: auto;
  line-height: 1.8;
  font-family: KaiTi;
  color: #333;
  padding: 10px;
  background: #faf6ee;
  border-radius: 4px;
  white-space: pre-wrap;
}
.text-count-bar { text-align: right; font-size: 12px; color: #999; margin-top: 8px; }

.ancient-textarea :deep(.el-textarea__inner) { font-family: KaiTi; font-size: 15px; background: #fafafa; }

.action-bar { display: flex; justify-content: space-between; align-items: center; margin-top: 10px; }
.text-count { font-size: 12px; color: #999; }

.process-card { border: 1px solid #e6dcc8; background: #fffdf6; }
.process-steps { display: flex; flex-direction: column; gap: 10px; }
.process-step { display: flex; gap: 12px; align-items: flex-start; padding: 10px; border-radius: 8px; background: #fafafa; border: 1px solid #eee; }
.process-step.completed { border-color: #67c23a; background: #f0f9eb; }
.process-step.running { border-color: #409eff; background: #ecf5ff; }
.process-step.failed { border-color: #f56c6c; background: #fef0f0; }
.process-step.skipped { border-color: #dcdfe6; background: #f5f7fa; opacity: 0.7; }

.step-indicator { flex-shrink: 0; }
.indicator {
  width: 28px; height: 28px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-weight: bold; font-size: 14px; color: #fff;
}
.indicator.completed { background: #67c23a; }
.indicator.running { background: #409eff; }
.indicator.failed { background: #f56c6c; }
.indicator.skipped { background: #909399; }
.indicator.pending { background: #dcdfe6; color: #606266; }
.spin-icon { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

.step-content { flex: 1; min-width: 0; }
.step-name { font-weight: bold; color: #303133; font-size: 14px; }
.step-detail { color: #606266; font-size: 12px; margin-top: 2px; }
.step-time { color: #909399; font-size: 11px; margin-top: 2px; }

.result-panel {
  flex: 1;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e6dcc8;
  padding: 20px;
  overflow-y: auto;
}

.empty-result { display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100%; color: #999; }
.big-icon { font-size: 80px; color: #d4a574; margin-bottom: 20px; }
.pipeline-intro { display: flex; flex-wrap: wrap; gap: 10px; justify-content: center; margin-top: 30px; max-width: 700px; }
.pipeline-step { padding: 8px 14px; background: #f3e8d3; border-radius: 20px; font-size: 13px; color: #5e482d; display: flex; align-items: center; gap: 5px; }
.pipeline-step.highlight { background: #8e3e3e; color: #fff; }
.step-num { width: 20px; height: 20px; background: #8e3e3e; color: #fff; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; font-size: 11px; font-weight: bold; }
.pipeline-step.highlight .step-num { background: #fff; color: #8e3e3e; }
.pipeline-arrow { color: #ccc; font-size: 18px; }

.result-content { animation: fadeIn 0.5s; }
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }

.agent-card { margin-bottom: 15px; border: 2px solid #b8860b; background: linear-gradient(135deg, #fffdf6 0%, #fdf4e3 100%); }
.agent-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.agent-title { font-weight: bold; color: #b8860b; font-size: 16px; }
.agent-content { line-height: 1.8; color: #333; white-space: pre-wrap; }
.agent-content :deep(strong) { color: #8e3e3e; }

.chat-card { margin-bottom: 15px; }
.chat-messages { max-height: 200px; overflow-y: auto; margin-bottom: 10px; padding: 10px; background: #fafafa; border-radius: 8px; }
.chat-message { display: flex; gap: 8px; margin-bottom: 10px; }
.chat-message.user { flex-direction: row-reverse; }
.chat-avatar { width: 28px; height: 28px; border-radius: 50%; background: #8e3e3e; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 12px; flex-shrink: 0; }
.chat-message.assistant .chat-avatar { background: #409eff; }
.chat-bubble { max-width: 80%; padding: 8px 12px; border-radius: 8px; background: #fff; border: 1px solid #e6dcc8; line-height: 1.6; }
.chat-message.user .chat-bubble { background: #ecf5ff; border-color: #d0e3ff; }

.chat-input { display: flex; gap: 8px; }

.result-tabs { border-radius: 8px; }
.tab-content { padding: 10px 0; }

.stats-row { display: flex; gap: 15px; margin-bottom: 20px; }
.stat-card { flex: 1; display: flex; flex-direction: column; align-items: center; padding: 15px; background: linear-gradient(135deg, #fdf8f0 0%, #f3e8d3 100%); border-radius: 8px; border: 1px solid #e6dcc8; }
.stat-num { font-size: 28px; font-weight: bold; color: #8e3e3e; font-family: Georgia; }
.stat-label { font-size: 12px; color: #666; margin-top: 5px; }

.section-title { font-size: 15px; font-weight: bold; color: #5e482d; margin: 15px 0 10px; padding-bottom: 5px; border-bottom: 1px solid #e6dcc8; }

.tag-list { display: flex; flex-wrap: wrap; gap: 8px; }
.empty-text { color: #999; font-size: 13px; }

.person-list { display: flex; flex-direction: column; gap: 10px; }
.person-card { border: 1px solid #e6dcc8; background: #fffdf6; }
.person-header { display: flex; align-items: center; gap: 10px; margin-bottom: 12px; flex-wrap: wrap; }
.person-name { font-weight: bold; color: #5e482d; font-size: 16px; font-family: KaiTi; }
.person-meta { display: flex; flex-direction: column; gap: 8px; padding: 10px; background: #faf6ee; border-radius: 6px; margin-bottom: 12px; }
.meta-item { display: flex; align-items: flex-start; gap: 8px; font-size: 13px; line-height: 1.6; }
.meta-label { color: #8e3e3e; font-weight: bold; flex-shrink: 0; }
.meta-value { color: #333; }
.person-section { margin-top: 10px; padding-top: 10px; border-top: 1px dashed #e6dcc8; }
.ps-title { font-size: 13px; font-weight: bold; color: #8e3e3e; margin-bottom: 6px; font-family: KaiTi; }
.ps-list { margin: 0; padding-left: 20px; color: #333; font-size: 13px; line-height: 1.8; }
.ps-item { margin-bottom: 4px; }
.ps-summary { color: #333; font-size: 13px; line-height: 1.8; background: #fdf8f0; padding: 8px 10px; border-radius: 4px; border-left: 3px solid #8e3e3e; }
.person-relations { display: flex; flex-direction: column; gap: 5px; }
.relation-item { display: flex; align-items: center; gap: 8px; font-size: 13px; }
.rel-arrow { color: #8e3e3e; font-weight: bold; }
.rel-target { color: #333; }

/* 事件群像深度分析 */
.section-block { margin-bottom: 15px; }
.collapse-title { display: flex; align-items: center; gap: 10px; font-weight: bold; color: #5e482d; }
.sub-count { color: #999; font-size: 12px; font-weight: normal; }
.enrich-block { display: flex; flex-direction: column; gap: 12px; padding: 5px 0; }
.enrich-row { display: flex; gap: 8px; align-items: flex-start; line-height: 1.7; }
.enrich-label { color: #8e3e3e; font-weight: bold; flex-shrink: 0; font-size: 13px; }
.enrich-text { color: #333; font-size: 13px; }
.enrich-list { display: flex; flex-direction: column; gap: 4px; }
.role-item { background: #fdf8f0; padding: 5px 10px; border-radius: 4px; border-left: 2px solid #b8860b; font-size: 13px; }
.enrich-ul { margin: 0; padding-left: 20px; color: #333; font-size: 13px; }
.enrich-ul li { margin-bottom: 4px; }

/* 故事化表达 */
.story-block { margin-bottom: 20px; border: 1px solid #e6dcc8; border-radius: 8px; background: linear-gradient(135deg, #fffdf6 0%, #fdf4e3 100%); overflow: hidden; }
.story-title-block { padding: 15px 20px; background: linear-gradient(135deg, #8e3e3e 0%, #a85050 100%); }
.story-main-title { color: #fff; font-size: 20px; font-weight: bold; font-family: KaiTi; letter-spacing: 2px; text-align: center; }
.story-content-block { padding: 20px; max-height: 500px; overflow-y: auto; }
.story-text { margin: 0; white-space: pre-wrap; font-family: "PingFang SC", "Microsoft YaHei", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; font-size: 15px; line-height: 2; color: #2c2c2c; letter-spacing: 0.2px; text-indent: 2em; }

.chapters-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 12px; }
.chapter-card { border: 1px solid #e6dcc8; border-radius: 6px; background: #fffdf6; padding: 12px; }
.chapter-header { font-weight: bold; color: #8e3e3e; font-family: "PingFang SC", "Microsoft YaHei", sans-serif; margin-bottom: 8px; padding-bottom: 6px; border-bottom: 1px dashed #e6dcc8; }
.chapter-body { line-height: 1.8; color: #333; font-size: 13px; font-family: "PingFang SC", "Microsoft YaHei", sans-serif; text-indent: 2em; }

.chains-container { display: flex; flex-direction: column; gap: 8px; }
.chain-item { display: flex; align-items: center; gap: 8px; padding: 8px 12px; background: #fdf8f0; border-radius: 6px; }
.chain-node { font-weight: bold; color: #5e482d; }
.chain-arrow { color: #8e3e3e; font-weight: bold; }

.type-stats { display: flex; flex-direction: column; gap: 8px; }
.type-bar { display: flex; align-items: center; gap: 10px; }
.type-name { width: 120px; font-size: 13px; color: #5e482d; }
.type-count { font-size: 12px; color: #999; width: 50px; }

.graph-visual { margin-bottom: 15px; border: 1px solid #e6dcc8; border-radius: 8px; overflow: hidden; }

.fade-in { animation: fadeIn 0.6s ease; }

.custom-scrollbar::-webkit-scrollbar { width: 6px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background: #dcc8a6; border-radius: 3px; }

/* Dialog styles */
.my-header { display: flex; justify-content: space-between; align-items: center; }
.close-btn { cursor: pointer; font-size: 18px; }
.book-title { color: #5e482d; font-family: KaiTi; font-weight: bold; }
.row-btn-active { color: #8e3e3e !important; }
.row-btn { color: #409eff; }

.dialog-footer { display: flex; justify-content: space-between; align-items: center; }
.selected-tip { color: #5e482d; }
.placeholder { color: #999; }
.footer-btns { display: flex; gap: 10px; }

:deep(.el-dialog__header) { padding: 15px 20px; border-bottom: 1px solid #e6dcc8; }
:deep(.el-dialog__body) { padding: 20px; }
:deep(.el-dialog__footer) { padding: 15px 20px; border-top: 1px solid #e6dcc8; }
</style>

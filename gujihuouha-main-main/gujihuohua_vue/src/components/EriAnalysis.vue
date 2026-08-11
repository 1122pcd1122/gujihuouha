<template>
  <div class="analysis-container fade-in">
    <h2 class="gufeng-title">古籍事件关系识别</h2>

    <div class="main-layout">
      <!-- 左侧：输入区域 -->
      <div class="input-panel paper-texture">
        <div class="panel-header">
          <span class="panel-title">事件关系分析</span>
          <el-button type="primary" link @click="fillExample" class="example-btn">
            <el-icon><EditPen /></el-icon> 填入示例
          </el-button>
        </div>

        <el-form :model="singleForm" label-position="top" class="analysis-form">
          <el-form-item label="古籍原句">
            <el-input 
              v-model="singleForm.text" 
              type="textarea" 
              :rows="4" 
              class="ancient-input" 
              placeholder="请输入待分析的古籍文本..." 
            />
          </el-form-item>

          <div class="trigger-row">
            <el-form-item label="头部触发词 (Head)" class="trigger-item">
              <el-input v-model="singleForm.head_trigger" placeholder="如：令" />
            </el-form-item>
            <div class="trigger-arrow">
              <el-icon><Right /></el-icon>
            </div>
            <el-form-item label="尾部触发词 (Tail)" class="trigger-item">
              <el-input v-model="singleForm.tail_trigger" placeholder="如：入" />
            </el-form-item>
          </div>

          <div class="action-area">
            <el-button type="primary" class="gufeng-btn run-btn" @click="predictManual" :loading="singleLoading">
              <el-icon style="margin-right:8px"><Connection /></el-icon> 开始识别
            </el-button>
          </div>
        </el-form>
      </div>

      <!-- 右侧：结果展示 -->
      <div class="result-panel">
        <div v-if="!singleResultStr" class="empty-state">
          <div class="empty-icon-bg">
            <el-icon :size="60" color="#dcc8a6"><Connection /></el-icon>
          </div>
          <p class="empty-text">请输入文本并点击识别</p>
          <p class="empty-subtext">系统将分析事件之间的因果、并列、顺承关系</p>
        </div>

        <div v-else class="result-content fade-in">
          <!-- 单条识别结果 -->
          <div v-if="singleResultStr" class="single-result">
            <!-- 核心结果卡片 -->
            <div class="result-card">
              <div class="card-label">识别结果</div>
              <div class="relation-display">
                <div class="trigger-box head">{{ singleForm.head_trigger }}</div>
                <div class="relation-arrow">
                  <div class="relation-tag" :class="getRelationClass(singleResultStr)">
                    {{ singleResultStr }}
                  </div>
                  <div class="arrow-line"></div>
                </div>
                <div class="trigger-box tail">{{ singleForm.tail_trigger }}</div>
              </div>
            </div>

            <!-- 置信度分析 -->
            <div class="prob-card">
              <div class="card-label">置信度分析</div>
              <div class="prob-list">
                <div v-for="(prob, type) in singleProbabilities" :key="type" class="prob-item">
                  <div class="prob-info">
                    <span class="prob-name">{{ type }}</span>
                    <span class="prob-val">{{ (prob * 100).toFixed(2) }}%</span>
                  </div>
                  <el-progress 
                    :percentage="Math.round(prob * 100)" 
                    :color="getProbColor(type)" 
                    :stroke-width="10"
                    :show-text="false"
                  />
                </div>
              </div>
            </div>

            <!-- 解释说明 -->
            <div class="desc-card">
              <div class="card-label">关系说明</div>
              <p class="desc-text" v-if="singleResultStr === '因果'">
                <el-icon><InfoFilled /></el-icon> 
                <strong>因果关系：</strong> 表示前一个事件是后一个事件的原因，或者后一个事件是前一个事件的结果。
              </p>
              <p class="desc-text" v-else-if="singleResultStr === '并列'">
                <el-icon><InfoFilled /></el-icon> 
                <strong>并列关系：</strong> 表示两个事件地位平等，同时发生或无明显时间先后顺序。
              </p>
              <p class="desc-text" v-else-if="singleResultStr === '顺承'">
                <el-icon><InfoFilled /></el-icon> 
                <strong>顺承关系：</strong> 表示两个事件按照时间顺序依次发生，前一个事件结束后，后一个事件紧接着发生。
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>

  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { Connection, Right, EditPen, InfoFilled } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'

// 状态变量
const singleLoading = ref(false)
const singleResultStr = ref('')
const singleProbabilities = ref({})
const singleForm = reactive({ 
  text: '', 
  head_trigger: '', 
  tail_trigger: '' 
})

// 填入示例
const fillExample = () => {
  singleForm.text = '韩信破齐，自立为齐王。'
  singleForm.head_trigger = '破'
  singleForm.tail_trigger = '立'
  singleResultStr.value = ''
  singleProbabilities.value = {}
}

// 单条识别
const predictManual = async () => {
  if (!singleForm.text || !singleForm.head_trigger || !singleForm.tail_trigger) {
    return ElMessage.warning('请填写完整信息：原句、头部触发词、尾部触发词')
  }
  
  singleLoading.value = true
  singleResultStr.value = ''
  singleProbabilities.value = {}
  
  try {
    const res = await axios.post('http://localhost:5004/predict', {
      text: singleForm.text,
      head_trigger: singleForm.head_trigger,
      tail_trigger: singleForm.tail_trigger
    })
    
    if (res.data.status === 'success') {
      singleResultStr.value = res.data.predicted_relation
      singleProbabilities.value = res.data.probabilities || {}
      ElMessage.success('识别成功')
    } else {
      let errorMsg = res.data.error || '未知错误'
      ElMessage.error('识别失败: ' + errorMsg)
    }
  } catch (e) {
    console.error(e)
    let errorMsg = e.response?.data?.error || e.message
    ElMessage.error('调用失败: ' + errorMsg)
  } finally {
    singleLoading.value = false
  }
}

// 辅助函数
const getRelationClass = (relation) => {
  const map = {
    '因果': 'tag-causality',
    '并列': 'tag-parallel',
    '顺承': 'tag-succession'
  }
  return map[relation] || 'tag-default'
}

const getProbColor = (type) => {
  const map = {
    '因果': '#f56c6c',
    '并列': '#e6a23c',
    '顺承': '#67c23a'
  }
  return map[type] || '#409eff'
}
</script>

<style scoped>
.analysis-container {
  height: 100vh;
  padding: 20px;
  background: #fcf9f2;
}

.gufeng-title {
  color: #5e482d;
  margin: 0 0 20px 0;
  font-size: 24px;
  font-weight: bold;
  border-left: 4px solid #8e3e3e;
  padding-left: 15px;
}

.main-layout {
  display: flex;
  gap: 20px;
  height: calc(100% - 60px);
}

.input-panel {
  width: 400px;
  flex-shrink: 0;
  background: #fffdf6;
  border-radius: 8px;
  border: 1px solid #e6dcc8;
  padding: 20px;
  overflow-y: auto;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
  padding-bottom: 10px;
  border-bottom: 1px solid #e6dcc8;
}

.panel-title {
  font-size: 16px;
  font-weight: bold;
  color: #5e482d;
  font-family: KaiTi;
}

.header-btns {
  display: flex;
  gap: 8px;
}

.example-btn {
  color: #8e3e3e;
}

.analysis-form {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.ancient-input :deep(.el-textarea__inner) {
  font-family: KaiTi;
  font-size: 14px;
  background: #fafafa;
}

.trigger-row {
  display: flex;
  gap: 10px;
  align-items: flex-end;
}

.trigger-item {
  flex: 1;
}

.trigger-arrow {
  display: flex;
  align-items: center;
  padding-bottom: 25px;
  color: #8e3e3e;
}

.action-area {
  margin-top: 15px;
}

.gufeng-btn {
  background: #8e3e3e;
  border-color: #8e3e3e;
  width: 100%;
}

.gufeng-btn:hover {
  background: #a85050;
  border-color: #a85050;
}

.result-panel {
  flex: 1;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e6dcc8;
  padding: 20px;
  overflow-y: auto;
}

.empty-state {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #999;
}

.empty-icon-bg {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  background: #f5f0e5;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 15px;
}

.empty-text {
  font-size: 16px;
  color: #666;
  margin: 0;
}

.empty-subtext {
  font-size: 13px;
  color: #999;
  margin: 5px 0 0;
}

.result-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.fade-in {
  animation: fadeIn 0.5s;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

/* 单条结果 */
.result-card {
  background: #fdf8f0;
  border-radius: 8px;
  padding: 20px;
  border: 1px solid #e6dcc8;
}

.card-label {
  font-size: 14px;
  font-weight: bold;
  color: #5e482d;
  margin-bottom: 15px;
}

.relation-display {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 15px;
}

.trigger-box {
  padding: 12px 20px;
  background: #fff;
  border: 2px solid #8e3e3e;
  border-radius: 8px;
  font-size: 18px;
  font-weight: bold;
  color: #8e3e3e;
  font-family: KaiTi;
}

.relation-arrow {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
}

.relation-tag {
  padding: 8px 20px;
  border-radius: 20px;
  font-weight: bold;
  font-size: 16px;
  color: #fff;
}

.tag-causality { background: #f56c6c; }
.tag-parallel { background: #e6a23c; }
.tag-succession { background: #67c23a; }
.tag-default { background: #909399; }

.arrow-line {
  width: 60px;
  height: 2px;
  background: linear-gradient(90deg, #8e3e3e, #8e3e3e);
}

.prob-card {
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  border: 1px solid #e6dcc8;
}

.prob-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.prob-item {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.prob-info {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
}

.prob-name { color: #606266; }
.prob-val { color: #303133; font-weight: bold; }

.desc-card {
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  border: 1px solid #e6dcc8;
}

.desc-text {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  line-height: 1.6;
  color: #606266;
  margin: 0;
}

.book-title {
  color: #5e482d;
  font-weight: bold;
}

.dialog-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.selected-tip {
  color: #5e482d;
}

.footer-btns {
  display: flex;
  gap: 10px;
}
</style>

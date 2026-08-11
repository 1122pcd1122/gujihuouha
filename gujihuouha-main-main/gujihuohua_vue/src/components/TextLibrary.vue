<template>
  <div class="library-container fade-in">
    <div class="header-row">
      <h2 class="gufeng-title">珍藏语料库</h2>
      <el-button circle :icon="Refresh" @click="fetchList" title="刷新列表" />
    </div>

    <div class="table-box">
      <el-table
          v-loading="loading"
          :data="libraryList"
          style="width: 100%"
          height="100%"
          :header-cell-style="{background:'#f3e8d3', color:'#5e482d', borderColor:'#e6dcc8'}"
          :cell-style="{borderColor:'#f0e6d2', backgroundColor: 'transparent'}"
      >
        <el-table-column type="index" label="序" width="60" align="center" />
        <el-table-column prop="title" label="篇名" min-width="200">
          <template #default="scope">
            <span class="book-title">《{{ scope.row.title }}》</span>
          </template>
        </el-table-column>
        <el-table-column prop="char_count" label="字数" width="100" align="center" />
        <el-table-column prop="date" label="收录时间" width="180" align="center">
          <template #default="scope">
            {{ formatTime(scope.row.date) }}
          </template>
        </el-table-column>
        <el-table-column label="处置" width="150" align="center">
          <template #default="scope">
            <el-button size="small" type="warning" plain :icon="View" @click="handlePreview(scope.row)">预览</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog
        v-model="previewVisible"
        title="文稿阅览"
        width="800px"
        class="ancient-dialog"
        align-center
    >
      <div class="paper-panel custom-scrollbar">
        <div class="paper-bg">
          <h3 class="preview-title">{{ currentPreview.title }}</h3>
          <div class="text-content">
            <div v-for="(item, idx) in currentContent" :key="idx" class="text-line">
              <span class="index-seal">{{ item.index }}</span>
              <span class="content-char">{{ item.content }}</span>
            </div>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
/* eslint-disable no-undef */
import { ref, onMounted } from 'vue'
import { Refresh, View } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'

defineEmits(['use-record'])

const API_BASE = 'http://localhost:5010'

const loading = ref(false)
const libraryList = ref([])
const previewVisible = ref(false)
const currentPreview = ref({})
const currentContent = ref([])

const formatTime = (timeStr) => {
  if (!timeStr) return ''
  return timeStr.replace('T', ' ').substring(0, 16)
}

const fetchList = async () => {
  loading.value = true
  try {
    const res = await axios.get(`${API_BASE}/api/corpus/list`)
    if (res.data.status === 'success') {
      libraryList.value = res.data.data.map(item => ({
        title: item.title,
        date: item.date,
        char_count: item.char_count,
        preview: item.preview
      }))
    }
  } catch (e) {
    console.error(e)
    ElMessage.error('获取语料库失败: ' + (e.message || '请检查后端服务是否启动'))
  } finally {
    loading.value = false
  }
}

const handlePreview = async (row) => {
  currentPreview.value = row
  try {
    const res = await axios.post(`${API_BASE}/api/corpus/detail`, { title: row.title })
    if (res.data.status === 'success') {
      const content = res.data.data.content || ''
      const lines = content.split(/(?<=[。！？；\n])/).filter(l => l.trim())
      currentContent.value = lines.map((line, idx) => ({
        index: idx + 1,
        content: line.trim()
      }))
      previewVisible.value = true
    } else {
      ElMessage.error(res.data.message || '无法读取文件内容')
    }
  } catch (e) {
    console.error(e)
    ElMessage.error('无法读取文件内容')
  }
}

onMounted(() => {
  fetchList()
})

defineExpose({ fetchList })
</script>

<style scoped>
.library-container {
  height: 100%;
  display: flex;
  flex-direction: column;
}
.header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
  border-bottom: 2px solid #e6dcc8;
  padding-bottom: 10px;
}
.gufeng-title {
  margin: 0;
  color: #5e482d;
  font-weight: normal;
  font-size: 24px;
  border-left: 4px solid #8e3e3e;
  padding-left: 15px;
}
.table-box {
  flex: 1;
  background: #fff;
  padding: 10px;
  border-radius: 4px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.05);
  border: 1px solid #e6dcc8;
}
.book-title {
  font-weight: bold;
  color: #2c3e50;
  font-family: "KaiTi";
}
.fade-in { animation: fadeIn 0.6s ease; }
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }

.paper-panel {
  height: 500px;
  overflow-y: auto;
  background: #fffdf6;
  border: 1px solid #dcc8a6;
  padding: 20px;
}
.paper-bg {
  background-image: linear-gradient(90deg, transparent 95%, rgba(220, 200, 166, 0.3) 95%);
  background-size: 40px 100%;
  min-height: 100%;
}
.preview-title {
  text-align: center;
  font-family: "KaiTi";
  font-size: 22px;
  color: #5e482d;
  margin-bottom: 30px;
}
.text-line {
  display: flex;
  align-items: flex-start;
  margin-bottom: 16px;
  font-size: 18px;
  color: #2c3e50;
  line-height: 1.6;
  font-family: "KaiTi";
}
.index-seal {
  display: inline-block;
  min-width: 24px;
  height: 24px;
  line-height: 24px;
  text-align: center;
  background-color: #f3e8d3;
  color: #8f7d62;
  border-radius: 4px;
  font-size: 12px;
  margin-right: 12px;
  margin-top: 3px;
}
.content-char {
  border-bottom: 1px solid rgba(0,0,0,0.05);
  width: 100%;
}
.custom-scrollbar::-webkit-scrollbar { width: 6px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background: #dcc8a6; border-radius: 3px; }
</style>

<style>
.ancient-dialog .el-dialog__header {
  background-color: #fcf9f2;
  border-bottom: 1px solid #e6dcc8;
  margin-right: 0;
}
.ancient-dialog .el-dialog__title {
  font-family: "KaiTi";
  color: #5e482d;
  font-size: 20px;
}
.ancient-dialog .el-dialog__body {
  padding: 0;
  background-color: #fcf9f2;
}
</style>

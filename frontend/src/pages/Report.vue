<template>
  <div class="grid two">
    <section class="panel">
      <div class="button-row" style="justify-content:space-between; align-items:flex-start">
        <div>
          <span class="kicker">Learning Analytics</span>
          <h2>{{ report.title || `${storeState.topic}学习效果分析看板` }}</h2>
          <p class="muted">
            {{ report.summary || `围绕 ${storeState.topic} 汇总测评结果、薄弱点、成长轨迹和下一步路径调整。` }}
          </p>
        </div>
        <div class="report-actions">
          <div class="export-group">
            <button class="export-btn export-button" @click="exportReport('markdown')" :disabled="exporting">导出 MD</button>
            <button class="export-btn export-button" @click="exportReport('pptx')" :disabled="exporting">导出 PPTX</button>
            <button class="export-btn export-button" @click="exportReport('pdf')" :disabled="exporting">
              {{ exporting ? '导出中...' : '导出 PDF' }}
            </button>
            <button class="export-btn export-button" @click="exportNarration" :disabled="narrating">
              {{ narrating ? '生成中...' : '导出讲解稿' }}
            </button>
          </div>
          <button class="btn secondary-action-button" @click="generateAudio" :disabled="narrating">
            {{ narrating ? '处理中...' : '生成音频' }}
          </button>
          <button class="btn primary-action-button" @click="load(true)" :disabled="loading">
            {{ loading ? '生成中...' : '重新生成报告' }}
          </button>
        </div>
      </div>
      <div v-if="voiceNotice" class="status-box"><span class="dot"></span>{{ voiceNotice }}</div>
      <div v-if="error" class="alert">{{ error }}</div>

      <div class="stat-grid" style="margin-bottom:18px">
        <div class="stat-card">
          <span class="badge green">本次测评</span>
          <strong>{{ report.score_percent || 72 }}分</strong>
          <p class="muted">自动判分结果</p>
        </div>
        <div class="stat-card">
          <span class="badge">成长积分</span>
          <strong>{{ growth.points || 0 }}</strong>
          <p class="muted">持续学习积累</p>
        </div>
        <div class="stat-card">
          <span class="badge purple">提问次数</span>
          <strong>{{ report.behavior?.questions_asked || 4 }}</strong>
          <p class="muted">主动学习行为</p>
        </div>
        <div class="stat-card">
          <span class="badge amber">学习时长</span>
          <strong>{{ report.behavior?.study_minutes || 135 }}</strong>
          <p class="muted">分钟</p>
        </div>
      </div>

      <div class="grid two">
        <div class="panel compact"><h3>知识点掌握度</h3><EChart :option="barOption" /></div>
        <div class="panel compact"><h3>错题分布</h3><EChart :option="radarOption" /></div>
      </div>

      <section class="panel compact" style="margin-top:18px">
        <h3>长效记忆计划</h3>
        <div v-if="memoryPlan.length" class="grid two">
          <div v-for="item in memoryPlan.slice(0, 4)" :key="item.id || item.topic" class="memory-card" :class="riskClass(item.risk)">
            <div class="button-row" style="justify-content:space-between">
              <strong>{{ item.topic }}</strong>
              <span class="badge" :class="riskBadge(item.risk)">{{ item.risk }}</span>
            </div>
            <p class="muted">保持率：{{ Math.round((item.retention || 0) * 100) }}% · 下次复习：{{ item.next_review }}</p>
            <p>{{ item.task }}</p>
          </div>
        </div>
        <p v-else class="muted">完成一次在线测评后，系统会根据错题生成间隔重复计划。</p>
      </section>

      <h3>下一步学习建议</h3>
      <div class="button-row"><span v-for="item in (report.next_steps || fallbackReport().next_steps)" :key="item" class="tag">{{ item }}</span></div>
      <div class="status-box">
        <span class="dot"></span>
        系统会根据测评结果反向定位薄弱知识点，并建议调整后续资源生成重点和学习路径。
      </div>
    </section>

    <aside class="panel">
      <span class="kicker">Mastery</span>
      <h3>总体掌握度</h3>
      <ProgressRing :value="report.overall_mastery || 0.62" />
      <h3 style="margin-top:18px">薄弱点分析</h3>
      <div class="button-row"><span v-for="w in (report.weak_points || fallbackReport().weak_points)" :key="w" class="tag">{{ w }}</span></div>
      <h3 style="margin-top:18px">路径调整建议</h3>
      <p class="risk">{{ report.path_adjustment || fallbackReport().path_adjustment }}</p>
      <h3 style="margin-top:18px">成长轨迹</h3>
      <div v-if="timeline.length" class="timeline compact-timeline">
        <div v-for="item in timeline.slice(0, 6)" :key="`${item.time}-${item.event}`" class="timeline-item">
          <strong>{{ item.event }}</strong>
          <p class="muted">{{ item.time }} · +{{ item.points }} 分</p>
        </div>
      </div>
      <p v-else class="muted">完成测评、生成资源或辅导提问后，这里会记录学习成就。</p>
    </aside>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../api/client'
import EChart from '../components/EChart.vue'
import ProgressRing from '../components/ProgressRing.vue'
import { normalizeList, useLearningStore } from '../stores/learningStore'

const learningStore = useLearningStore()
const storeState = learningStore.state
const report = ref(storeState.report || {})
const exporting = ref(false)
const narrating = ref(false)
const loading = ref(false)
const voiceNotice = ref('')
const error = ref('')
const ttsEnabled = ref(false)

const growth = computed(() => storeState.growth || { points: 0, timeline: [] })
const timeline = computed(() => (growth.value.timeline || []).slice().reverse())
const memoryPlan = computed(() => Array.isArray(storeState.memoryPlan) && storeState.memoryPlan.length
  ? storeState.memoryPlan
  : Array.isArray(report.value.memory_plan) ? report.value.memory_plan : [])

function fallbackReport(topic = storeState.topic || '傅里叶变换') {
  const weak = normalizeList(storeState.weakPoints, ['核心概念', '方法步骤', '迁移应用'])
  return {
    title: `${topic}学习效果分析看板`,
    summary: `当前为离线演示报告，围绕 ${topic} 汇总掌握度、薄弱点和下一步学习建议。`,
    score_percent: 72,
    overall_mastery: 0.62,
    knowledge_mastery: Object.fromEntries(weak.slice(0, 4).map((item, index) => [item, Math.max(0.42, 0.68 - index * 0.08)])),
    mistake_distribution: Object.fromEntries(weak.slice(0, 4).map((item, index) => [item, Math.max(0.18, 0.46 - index * 0.05)])),
    weak_points: weak,
    next_steps: [`复习 ${weak[0]}`, `完成 ${topic} 专项练习`, '根据错题调整学习路径'],
    path_adjustment: `建议先巩固 ${weak[0]}，再进入综合实验或项目实践。`,
    behavior: { questions_asked: 4, study_minutes: 135 }
  }
}

async function load(force = false) {
  if (loading.value) return
  loading.value = true
  error.value = ''
  try {
    await learningStore.hydrateRemote(api)
    if (!force && Object.keys(storeState.report || {}).length) {
      report.value = storeState.report
      return
    }
    if (force || !Object.keys(storeState.report || {}).length) {
      report.value = await api.generateReportStream('demo-student', {
        onStatus: (message) => { if (message) voiceNotice.value = message },
        onPreview: (message) => { if (message) voiceNotice.value = message },
        onProgress: (value, data) => {
          const message = data?.message || voiceNotice.value || '正在生成学习报告...'
          voiceNotice.value = `${message} ${Math.round(Number(value) || 0)}%`
        }
      })
    } else report.value = storeState.report
    learningStore.setReport(report.value)
    const award = learningStore.awardPoints('report_generate', storeState.topic, 10, { category: 'generate' })
    if (force) {
      voiceNotice.value = award.awarded ? `报告已重新生成，${award.message}` : '报告已重新生成，本次不重复增加积分。'
    }
    if (!storeState.memoryPlan?.length) learningStore.updateMemoryFromExam(storeState.examResult || {})
    await learningStore.saveRemote(api)
  } catch (err) {
    error.value = err.message || '学习报告生成失败。'
    report.value = fallbackReport()
    learningStore.setReport(report.value)
    if (!storeState.memoryPlan?.length) learningStore.updateMemoryFromExam(storeState.examResult || {})
  } finally {
    loading.value = false
  }
}

function triggerDownload(filename) {
  const link = document.createElement('a')
  link.href = api.downloadUrl(filename)
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
}

async function exportReport(format = 'pdf') {
  if (exporting.value) return
  exporting.value = true
  error.value = ''
  try {
    const title = `${storeState.topic}学习效果报告`
    const payload = { ...report.value, topic: storeState.topic, resource_package: storeState.resourcePackage, knowledge_graph: storeState.knowledgeGraph }
    const res = format === 'pptx'
      ? await api.exportPptx(title, payload)
      : format === 'pdf'
        ? await api.exportPdf(title, payload)
        : await api.exportMarkdown(title, payload)
    await api.downloadExportResult(res, `${title}.${format === 'pptx' ? 'pptx' : format === 'pdf' ? 'pdf' : 'md'}`)
    const award = learningStore.awardPoints('resource_export', storeState.topic, 15, { oncePerDay: true, badge: '导出学习资源包' })
    await learningStore.saveRemote(api)
    voiceNotice.value = award.awarded ? `导出完成，${award.message}` : '导出完成，本次不重复增加积分。'
  } catch (err) {
    error.value = err.message || '报告导出失败。'
  } finally {
    exporting.value = false
  }
}

async function exportNarration() {
  if (narrating.value) return
  narrating.value = true
  voiceNotice.value = ''
  try {
    const title = `${storeState.topic}学习报告讲解稿`
    const payload = { ...report.value, topic: storeState.topic, resource_package: storeState.resourcePackage, knowledge_graph: storeState.knowledgeGraph }
    const res = await api.exportNarration(title, payload)
    await api.downloadExportResult(res, `${title}.md`)
    const award = learningStore.awardPoints('narration_export', storeState.topic, 10, { oncePerDay: true, badge: '导出讲解稿' })
    await learningStore.saveRemote(api)
    voiceNotice.value = award.awarded
      ? `讲解稿已生成，可用于课堂汇报、复习朗读或后续语音合成。${award.message}`
      : '讲解稿已生成，本次不重复增加积分。'
  } catch (err) {
    voiceNotice.value = err.message || '讲解稿导出失败。'
  } finally {
    narrating.value = false
  }
}

async function generateAudio() {
  if (narrating.value) return
  narrating.value = true
  voiceNotice.value = ''
  try {
    const title = `${storeState.topic}学习报告音频`
    const payload = { ...report.value, topic: storeState.topic, resource_package: storeState.resourcePackage, knowledge_graph: storeState.knowledgeGraph }
    const res = await api.exportAudio(title, payload)
    await api.downloadExportResult(res, `${title}.md`)
    const award = learningStore.awardPoints('narration_export', storeState.topic, 10, { oncePerDay: true, badge: '导出讲解稿' })
    await learningStore.saveRemote(api)
    voiceNotice.value = res.message || (ttsEnabled.value ? '音频生成完成。' : '当前未配置语音合成服务，已生成可下载的讲解稿。')
    if (!award.awarded) voiceNotice.value += ' 本次不重复增加积分。'
  } catch (err) {
    voiceNotice.value = err.message || '音频生成失败，已保留讲解稿导出能力。'
  } finally {
    narrating.value = false
  }
}

function riskClass(risk) {
  return risk === '高风险' ? 'risk-high' : risk === '中风险' ? 'risk-mid' : 'risk-low'
}

function riskBadge(risk) {
  return risk === '高风险' ? 'amber' : risk === '中风险' ? 'purple' : 'green'
}

const barOption = computed(() => {
  const data = Object.keys(report.value.knowledge_mastery || {}).length
    ? report.value.knowledge_mastery
    : fallbackReport().knowledge_mastery
  return {
    tooltip: {},
    grid: { left: 36, right: 12, bottom: 70, top: 20 },
    xAxis: { type: 'category', data: Object.keys(data), axisLabel: { rotate: 24, color: '#64748b' } },
    yAxis: { type: 'value', max: 1, axisLabel: { color: '#64748b' } },
    series: [{ type: 'bar', data: Object.values(data), itemStyle: { color: '#7fb3d5', borderRadius: [8, 8, 0, 0] } }]
  }
})

const radarOption = computed(() => {
  const data = Object.keys(report.value.mistake_distribution || {}).length
    ? report.value.mistake_distribution
    : fallbackReport().mistake_distribution
  const names = Object.keys(data)
  return {
    tooltip: {},
    radar: { indicator: names.map(name => ({ name, max: 1 })), radius: 100, axisName: { color: '#64748b' } },
    series: [{ type: 'radar', data: [{ value: Object.values(data), name: '测试表现', areaStyle: { opacity: 0.22, color: '#b8e0d2' }, lineStyle: { color: '#4f6bed' } }] }]
  }
})

onMounted(async () => {
  await load(false)
  try {
    const res = await api.getIflytekSettings()
    ttsEnabled.value = Boolean(res.config?.enabled_services?.tts)
  } catch {
    ttsEnabled.value = false
  }
})
</script>

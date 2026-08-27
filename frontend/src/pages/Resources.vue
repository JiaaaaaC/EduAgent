<template>
  <div class="grid two">
    <section class="grid">
      <div class="panel">
        <span class="kicker">Multi-Agent Resource Factory</span>
        <h2>多智能体协同资源生成</h2>
        <p class="muted">输入学习主题，系统会按当前学习画像检索知识库，并生成讲义、思维导图、练习题、实验案例、PPT 大纲等资源包。</p>
        <label>学习主题<input v-model="topic" /></label>
        <div class="button-row" style="margin-top:12px">
          <span v-for="type in resourceTypes" :key="type" class="tag">{{ type }}</span>
        </div>
        <div class="solution-strip">
          <strong>多模态学习资源包</strong>
          <span>文本讲义</span>
          <span>PPT</span>
          <span>题库</span>
          <span>知识图谱</span>
          <span>微课脚本</span>
          <span>动画脚本</span>
          <span>实验案例</span>
          <span>实践项目材料</span>
          <span>学习报告</span>
        </div>
        <p class="muted">当前画像目标：{{ storeState.goal || '待生成' }}。资源包面向“课前预习、课中练习、课后复盘”连续学习场景生成。</p>
        <div class="button-row" style="margin-top:14px">
          <button class="btn" @click="generate" :disabled="loading">{{ loading ? '多 Agent 生成中...' : '生成学习资源包' }}</button>
          <span class="muted">{{ loading ? statusMessage : '点击后展示 Agent 工作流、可信度和审核结果' }}</span>
        </div>
        <div class="progress" style="margin-top:14px"><span :style="{ width: `${progress}%` }"></span></div>
      </div>

      <div class="resources-grid">
        <ResourceCard v-for="item in resources" :key="item.id" :resource="item" @export="exportOne" @detail="selected = item" />
      </div>
    </section>

    <aside class="panel">
      <span class="kicker">Agent Workflow</span>
      <h3>执行状态</h3>
      <AgentWorkflow :agents="agents" />
    </aside>

    <div v-if="selected" class="modal-mask" @click.self="selected = null">
      <div class="modal">
        <div class="button-row" style="justify-content:space-between">
          <div><span class="tag">{{ selected.type }}</span><h2>{{ selected.title }}</h2></div>
          <div class="button-row">
            <div class="export-group">
              <button class="export-btn" @click="exportOne(selected, 'markdown')" :disabled="exporting">导出 MD</button>
              <button class="export-btn" @click="exportOne(selected, 'pptx')" :disabled="exporting">导出 PPTX</button>
              <button class="export-btn" @click="exportOne(selected, 'pdf')" :disabled="exporting">导出 PDF</button>
            </div>
            <button class="btn secondary" @click="selected = null">关闭</button>
          </div>
        </div>
        <MarkdownBlock :content="selected.content" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref, watch } from 'vue'
import { api } from '../api/client'
import AgentWorkflow from '../components/AgentWorkflow.vue'
import MarkdownBlock from '../components/MarkdownBlock.vue'
import ResourceCard from '../components/ResourceCard.vue'
import { useLearningStore } from '../stores/learningStore'

const learningStore = useLearningStore()
const storeState = learningStore.state
const topic = ref(storeState.topic || '决策树与随机森林')
const loading = ref(false)
const progress = ref(0)
const statusMessage = ref('')
const selected = ref(null)
const exporting = ref(false)
const resources = ref(storeState.resources || [])
const resourceTypes = ['学习讲义', '知识图谱', '思维导图', '练习题', '实验 / 实操案例', 'PPT 大纲', '微课脚本', '拓展阅读', '学习检测']
const agents = ref([
  { name: 'ProfileAgent', role: '分析学生画像', status: '等待中' },
  { name: 'RetrieverAgent', role: '检索课程知识库', status: '等待中' },
  { name: 'PlannerAgent', role: '规划学习路径', status: '等待中' },
  { name: 'ContentAgent', role: '生成学习讲义', status: '等待中' },
  { name: 'MindMapAgent', role: '生成思维导图', status: '等待中' },
  { name: 'ExerciseAgent', role: '生成练习题', status: '等待中' },
  { name: 'ExperimentAgent', role: '生成代码实验', status: '等待中' },
  { name: 'ReviewAgent', role: '防幻觉审核', status: '等待中' }
])

function updateAgent(event) {
  if (!event?.name) return
  agents.value = agents.value.map(agent => {
    if (agent.name !== event.name) return agent
    return {
      ...agent,
      status: event.status || agent.status,
      message: event.message || agent.message
    }
  })
}

async function generate() {
  if (loading.value) return
  loading.value = true
  progress.value = 6
  resources.value = []
  statusMessage.value = '正在启动多智能体资源生成...'
  agents.value = agents.value.map(agent => ({ ...agent, status: 'waiting', message: '等待调度' }))
  try {
    learningStore.setTopic(topic.value)
    let res
    try {
      res = await api.generateResourcesStream(topic.value, 'demo-student', {
        onStatus: (message) => { if (message) statusMessage.value = message },
        onPreview: (message) => { if (message) statusMessage.value = message },
        onProgress: (value) => { progress.value = Math.max(progress.value, Number(value) || 0) },
        onAgent: updateAgent,
        onWarning: (message) => { if (message) statusMessage.value = message }
      })
    } catch (streamError) {
      statusMessage.value = '流式生成暂不可用，正在切换为普通生成...'
      res = await api.generateResources(topic.value)
    }
    progress.value = 100
    agents.value = Array.isArray(res?.agent_status) && res.agent_status.length ? res.agent_status : agents.value.map(agent => ({ ...agent, status: 'done' }))
    resources.value = Array.isArray(res?.resources) ? res.resources : []
    learningStore.setResourceResult(res || { topic: topic.value, resources: resources.value, agent_status: agents.value })
    await learningStore.saveRemote(api)
    statusMessage.value = res?.used_mock && res?.llm_provider !== 'mock'
      ? '模型增强未完成，已使用离线模板补全资源包。'
      : '资源包生成完成。'
  } catch (error) {
    statusMessage.value = error.message || '资源生成失败，请稍后重试。'
  } finally {
    loading.value = false
  }
}

async function exportOne(resource, format = 'markdown') {
  if (exporting.value) return
  exporting.value = true
  try {
    const content = {
      ...(storeState.resourcePackage || {}),
      title: resource.title,
      topic: storeState.topic,
      summary: resource.summary,
      type: resource.type,
      difficulty: resource.difficulty,
      estimated_time: resource.estimated_time,
      sources: resource.sources,
      content: resource.content
    }
    const res = format === 'pptx'
      ? await api.exportPptx(resource.title, content)
      : format === 'pdf'
        ? await api.exportPdf(resource.title, content)
        : await api.exportMarkdown(resource.title, content)
    await api.downloadExportResult(res, `${resource.title}.${format === 'pptx' ? 'pptx' : format === 'pdf' ? 'pdf' : 'md'}`)
    learningStore.awardPoints('resource_export', storeState.topic, 15, { oncePerDay: true, badge: '导出学习资源包' })
    await learningStore.saveRemote(api)
  } catch (error) {
    alert(error.message || '导出失败，请稍后重试')
  } finally {
    exporting.value = false
  }
}

onMounted(async () => {
  await learningStore.hydrateRemote(api)
  topic.value = storeState.topic || topic.value
  resources.value = storeState.resources || []
  if (storeState.agentStatus?.length) agents.value = storeState.agentStatus
})

watch(topic, (value) => {
  learningStore.setTopic(value)
})
</script>

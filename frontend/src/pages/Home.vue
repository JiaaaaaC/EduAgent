<template>
  <div class="grid">
    <section class="hero">
      <div>
        <span class="badge green">Mock LLM 可离线演示</span>
        <h2>EduAgent 智能学习平台</h2>
        <p>
          基于大模型、多智能体与知识库检索，构建“画像—知识检索—资源生成—路径规划—智能辅导—测评反馈—报告分析—长效记忆”的个性化学习闭环。
        </p>
        <div class="button-row">
          <RouterLink class="btn primary-action-button" to="/profile">开始生成个性化学习方案</RouterLink>
          <RouterLink class="btn ghost" to="/resources">查看多 Agent 生成</RouterLink>
          <button class="btn secondary-action-button" @click="runDemo" :disabled="demoRunning">
            {{ demoRunning ? '演示运行中...' : '一键演示闭环' }}
          </button>
        </div>
      </div>
      <div class="hero-visual">
        <div class="flow-line">
          <span>学习画像</span><span>RAG 检索</span><span>资源生成</span><span>测评诊断</span><span>路径调整</span>
        </div>
        <div class="panel">
          <span class="kicker">演示场景</span>
          <h3>{{ storeState.profile?.major || '高校学生' }} · {{ storeState.profile?.grade || '本科生' }}</h3>
          <p class="muted">
            课程：{{ storeState.course }}<br />
            目标：{{ storeState.goal }}<br />
            主题：{{ storeState.topic }}<br />
            偏好：{{ preferenceText }}
          </p>
        </div>
      </div>
    </section>

    <section v-if="demoSteps.length" class="panel">
      <div class="button-row" style="justify-content:space-between">
        <div>
          <span class="kicker">Demo Mode</span>
          <h3>参赛演示模式</h3>
          <p class="muted">按完整闭环自动执行画像、图谱、资源、路径、测评和报告生成，适合答辩现场快速展示。</p>
        </div>
        <span class="badge" :class="demoRunning ? 'amber' : 'green'">{{ demoRunning ? '执行中' : '已就绪' }}</span>
      </div>
      <div class="progress" style="margin:12px 0"><span :style="{ width: `${demoProgress}%` }"></span></div>
      <div class="button-row">
        <span v-for="step in demoSteps" :key="step.name" class="tag">{{ step.done ? '✓ ' : '' }}{{ step.name }}</span>
      </div>
      <div v-if="demoMessage" class="status-box"><span class="dot"></span>{{ demoMessage }}</div>
    </section>

    <section class="stat-grid">
      <div v-for="item in status" :key="item.label" class="stat-card">
        <span class="badge" :class="item.type">{{ item.state }}</span>
        <strong>{{ item.label }}</strong>
        <p class="muted">{{ item.desc }}</p>
      </div>
    </section>

    <section class="panel hero-soft">
      <div class="button-row" style="justify-content:space-between; align-items:flex-start">
        <div>
          <span class="kicker">Learning Growth</span>
          <h3>学习成长概览</h3>
          <p class="muted">系统记录画像、资源包、知识图谱、辅导提问、在线测评和路径调整，让学生看到持续积累，同时避免重复点击刷分。</p>
        </div>
        <RouterLink class="btn ghost" to="/memory">查看长效记忆</RouterLink>
      </div>
      <div class="memory-stats">
        <div class="stat-card"><span class="badge green">成长积分</span><strong>{{ growth.points || 0 }}</strong><p class="muted">按真实学习行为累计</p></div>
        <div class="stat-card"><span class="badge purple">成就徽章</span><strong>{{ (growth.badges || []).length }}</strong><p class="muted">{{ (growth.badges || []).slice(0, 2).join('、') || '完成学习任务后解锁' }}</p></div>
        <div class="stat-card"><span class="badge amber">解锁知识</span><strong>{{ (growth.unlocked_knowledge || []).length }}</strong><p class="muted">{{ (growth.unlocked_knowledge || []).slice(0, 2).join('、') || storeState.topic }}</p></div>
      </div>
    </section>

    <section class="grid two">
      <div class="panel">
        <span class="kicker">学习痛点分析</span>
        <h3>新时代大学生课程学习中的典型问题</h3>
        <div class="solution-strip">
          <span v-for="item in painPoints" :key="item">{{ item }}</span>
        </div>
        <p class="muted">系统从资源组织、难度匹配、实践训练和反馈诊断四个角度切入，减少学生在海量资料中反复筛选和低效试错的成本。</p>
      </div>
      <div class="panel">
        <span class="kicker">系统解决方案</span>
        <h3>从个性化资源生成到学习效果增强</h3>
        <div class="solution-strip">
          <span v-for="item in solutions" :key="item">{{ item }}</span>
        </div>
        <p class="muted">EduAgent 不是单次内容生成工具，而是把画像、资源、路径、辅导、测评、反馈、记忆与教师审核串联起来的智能学习支持系统。</p>
      </div>
    </section>

    <section class="grid three">
      <div v-for="item in cards" :key="item.title" class="panel capability">
        <span class="tag">{{ item.badge }}</span>
        <h3>{{ item.title }}</h3>
        <p class="muted">{{ item.text }}</p>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../api/client'
import { normalizeList, useLearningStore } from '../stores/learningStore'

const learningStore = useLearningStore()
const storeState = learningStore.state
const growth = computed(() => storeState.growth || { points: 0, badges: [], unlocked_knowledge: [] })
const preferenceText = computed(() => normalizeList(storeState.resourcePreferences, ['知识图谱', '公式推导', '例题练习']).join('、'))
const weakPoints = computed(() => normalizeList(storeState.weakPoints, ['当前薄弱点']))
const demoRunning = ref(false)
const demoProgress = ref(0)
const demoMessage = ref('')
const demoSteps = ref([])

const status = [
  { label: 'Mock LLM', state: '已启用', type: 'green', desc: '无 API Key 也能完整演示' },
  { label: 'RAG 知识库', state: '已加载', type: '', desc: '内置课程资料并支持上传检索' },
  { label: '多智能体引擎', state: '可用', type: 'purple', desc: 'Profile / Retriever / Planner / Review 协同' },
  { label: '后端服务', state: '已连接', type: 'green', desc: 'FastAPI + SQLite + 本地配置' }
]

const cards = [
  { badge: 'Profile', title: '学习画像构建', text: '从自然语言中抽取专业、年级、目标、基础、偏好、薄弱点和掌握度。' },
  { badge: 'Agents', title: '多智能体资源生成', text: 'ProfileAgent、RetrieverAgent、PlannerAgent、KnowledgeGraphAgent、ExerciseAgent、ReviewAgent 协同工作。' },
  { badge: 'Graph', title: '知识图谱', text: '用节点和连线展示前置知识、核心公式、应用场景、易错点和测评反馈关系。' },
  { badge: 'Path', title: '个性化学习路径', text: '根据目标和薄弱点生成阶段目标、推荐资源、检测任务和动态调整建议。' },
  { badge: 'Tutor', title: '智能辅导角色矩阵', text: '讲解导师、质疑考官、错题分析师、学习规划师、心理陪伴师多视角辅导。' },
  { badge: 'Review', title: '防幻觉内容审核', text: 'RAG 来源引用、可信度评分、ReviewAgent 审核和低置信度提示共同约束生成质量。' }
]

const painPoints = ['学习资源分散', '内容难度不匹配', '缺少个性化路径', '缺少及时反馈', '理论与实践脱节', '学了容易遗忘']
const solutions = ['学习画像识别', 'RAG 知识库检索', '多模态资源包生成', '多智能体辅导', '测评诊断反馈', '长效记忆与教师审核']

function markStep(index, message) {
  demoSteps.value[index].done = true
  demoProgress.value = Math.round(((index + 1) / demoSteps.value.length) * 100)
  demoMessage.value = message
}

function demoStreamHandlers(index) {
  return {
    onStatus: (message) => { if (message) demoMessage.value = message },
    onPreview: (message) => { if (message) demoMessage.value = message },
    onProgress: (value, data) => {
      const stepProgress = Math.max(0, Math.min(100, Number(value) || 0))
      demoProgress.value = Math.round(((index + stepProgress / 100) / demoSteps.value.length) * 100)
      if (data?.message) demoMessage.value = data.message
    }
  }
}

async function runDemo() {
  if (demoRunning.value) return
  demoRunning.value = true
  demoProgress.value = 0
  demoMessage.value = ''
  demoSteps.value = [
    { name: '画像构建', done: false },
    { name: '知识图谱', done: false },
    { name: '资源包', done: false },
    { name: '学习路径', done: false },
    { name: '模拟测评', done: false },
    { name: '学习报告', done: false }
  ]
  try {
    const request = storeState.learningRequest || '我是人工智能专业大二学生，希望一周内掌握傅里叶变换，喜欢图解、公式推导和实验案例。'
    const profileRes = await api.extractProfileStream(request, 'demo-student', demoStreamHandlers(0))
    learningStore.setProfileResponse(profileRes)
    markStep(0, '学习画像已生成。')

    const graph = await api.generateKnowledgeGraphStream(
      { user_id: 'demo-student', topic: storeState.topic, profile: storeState.profile },
      demoStreamHandlers(1)
    )
    learningStore.setKnowledgeGraph(graph, graph.topic || storeState.topic)
    learningStore.awardPoints('graph_generate', graph.topic || storeState.topic, 20, { category: 'generate' })
    markStep(1, '知识图谱已生成。')

    const resources = await api.generateResourcesStream(storeState.topic, 'demo-student', demoStreamHandlers(2))
    learningStore.setResourceResult(resources)
    markStep(2, '多模态资源包已生成。')

    const pathPayload = {
      user_id: 'demo-student',
      topic: storeState.topic,
      course: storeState.course,
      goal: storeState.goal,
      profile: storeState.profile,
      weak_points: weakPoints.value,
      resource_preferences: normalizeList(storeState.resourcePreferences)
    }
    const path = await api.generatePathStream(pathPayload, demoStreamHandlers(3))
    learningStore.setPath(path.path || [], path.topic || storeState.topic)
    learningStore.awardPoints('path_regenerate', path.topic || storeState.topic, 15, { category: 'generate' })
    markStep(3, '学习路径已规划。')

    const exam = await api.examGenerateStream(storeState.topic, 'demo-student', demoStreamHandlers(4))
    learningStore.setExamQuestions(exam.questions || [], exam.topic || storeState.topic)
    const answers = Object.fromEntries((exam.questions || []).map(q => [q.id, q.answer]))
    const examResult = await api.examSubmit(answers, storeState.topic)
    learningStore.setExamResult(examResult)
    markStep(4, '模拟测评已完成。')

    const report = await api.generateReportStream('demo-student', demoStreamHandlers(5))
    learningStore.setReport(report)
    await learningStore.saveRemote(api)
    markStep(5, '完整演示闭环已就绪，可进入各页面查看。')
  } catch (err) {
    demoMessage.value = err.message || '演示流程执行失败，请确认后端服务已启动。'
  } finally {
    demoRunning.value = false
  }
}

onMounted(() => learningStore.hydrateRemote(api))
</script>

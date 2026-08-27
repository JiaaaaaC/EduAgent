<template>
  <div class="grid two">
    <section class="panel">
      <span class="kicker">System Design</span>
      <h2>系统说明与创新点</h2>
      <MarkdownBlock :content="content" />
    </section>
    <aside class="panel">
      <span class="kicker">Architecture</span>
      <h3>多智能体流程</h3>
      <AgentWorkflow :agents="agents" />
      <h3 style="margin-top:18px">技术栈</h3>
      <div class="button-row">
        <span class="tag">Vue3</span><span class="tag">FastAPI</span><span class="tag">SQLite</span>
        <span class="tag">ECharts</span><span class="tag">Mermaid</span><span class="tag">RAG</span>
      </div>
      <h3 style="margin-top:18px">本轮增强</h3>
      <div class="solution-strip">
        <span>知识图谱连线</span>
        <span>积分去重</span>
        <span>ReviewAgent</span>
        <span>教师看板</span>
        <span>演示模式</span>
      </div>

      <h3 style="margin-top:18px">开发诊断面板</h3>
      <div class="diagnostic-panel">
        <div><strong>当前路由</strong><span>{{ route.fullPath }}</span></div>
        <div><strong>当前主题</strong><span>{{ storeState.topic || '未设置' }}</span></div>
        <div><strong>Store 状态</strong><span>{{ storeReady }}</span></div>
        <div><strong>后端连接</strong><span>{{ backendStatus }}</span></div>
        <div><strong>模型 Provider</strong><span>{{ provider }}</span></div>
        <div><strong>最近 API</strong><span>{{ apiDiagnostics.lastPath || '暂无请求' }}</span></div>
        <div><strong>最近错误</strong><span>{{ lastError }}</span></div>
        <div><strong>localStorage</strong><span>{{ localStatus }}</span></div>
        <div><strong>图表库</strong><span>按需懒加载</span></div>
      </div>
    </aside>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { api, apiDiagnostics } from '../api/client'
import AgentWorkflow from '../components/AgentWorkflow.vue'
import MarkdownBlock from '../components/MarkdownBlock.vue'
import { useLearningStore } from '../stores/learningStore'

const route = useRoute()
const learningStore = useLearningStore()
const storeState = learningStore.state
const backendStatus = ref('检测中')
const provider = ref('mock')
const localStatus = ref('可用')
const storeReady = computed(() => storeState.topic ? '已加载' : '使用默认演示状态')
const lastError = computed(() => {
  const globalError = window.__EDUAGENT_LAST_ERROR__?.message
  return apiDiagnostics.lastError || globalError || '暂无'
})

onMounted(async () => {
  try {
    const key = 'eduagent.diagnostic.test'
    localStorage.setItem(key, 'ok')
    localStorage.removeItem(key)
    localStatus.value = '可用'
  } catch {
    localStatus.value = '不可用，已使用内存状态兜底'
  }
  try {
    await api.health()
    backendStatus.value = '已连接'
  } catch (error) {
    backendStatus.value = error.message || '未连接'
  }
  try {
    const res = await api.getLlmSettings()
    provider.value = res.config?.provider || 'mock'
  } catch {
    provider.value = 'mock'
  }
})

const agents = [
  { name: 'ProfileAgent', role: '读取画像与学习目标', status: '已完成', message: '提取学生基础、偏好和薄弱点。' },
  { name: 'RetrieverAgent', role: '检索课程知识库', status: '已完成', message: '召回来源片段并生成引用。' },
  { name: 'PlannerAgent', role: '规划学习路径', status: '已完成', message: '生成阶段目标与检测任务。' },
  { name: 'KnowledgeGraphAgent', role: '生成知识图谱', status: '已完成', message: '组织节点、关系和学习建议。' },
  { name: 'ContentAgent', role: '生成学习资源', status: '已完成', message: '生成讲义、题库、实验和脚本。' },
  { name: 'ReviewAgent', role: '防幻觉审核', status: '审核通过', message: '检查来源、可信度和难度匹配。' }
]

const content = `## 总体架构
EduAgent 不是单次内容生成工具，而是面向高校课程学习的智能体协同学习支持系统。系统围绕学习资源分散、难度不匹配、实践不足、反馈滞后和学了容易忘等问题，形成“画像—知识检索—资源生成—路径规划—智能辅导—测评反馈—报告分析—长效记忆”的闭环。

\`\`\`mermaid
flowchart LR
  Student[高校学生] --> UI[Vue3 学习工作台]
  UI --> API[FastAPI 服务]
  API --> Profile[学习画像]
  API --> RAG[RAG 知识库]
  API --> Graph[知识图谱]
  API --> Agents[多智能体编排]
  Agents --> Review[ReviewAgent 审核]
  API --> Report[测评与学习报告]
  Report --> Memory[长效记忆计划]
  Review --> Teacher[教师看板]
\`\`\`

## RAG 与防幻觉机制
1. 资源生成和智能辅导优先检索课程知识库与上传资料。
2. 生成结果展示依据来源、可信度和审核状态。
3. ReviewAgent 检查主题一致性、画像匹配度、来源依据和题目质量。
4. 低置信度内容进入教师看板，提示人工复核。

## 知识图谱
知识图谱根据当前主题生成中心主题、前置知识、核心知识、公式结构、应用场景、易错点、练习任务和测评反馈。图谱包含可见连线和关系标签，支持拖拽、缩放、筛选、重置视图和节点详情查看。真实模型失败时会自动使用离线 Mock 图谱，避免演示空白。

## 多模态资源包
资源包覆盖个性化讲义、PPT、PDF、Markdown、题库、知识图谱、微课脚本、动画脚本、实验案例、实践项目材料、语音讲解稿和教师审核版。导出的 PPTX / PDF / Markdown 会引用当前学习会话中的资源包和图谱，保证主题一致。

## 成长激励与长效记忆
系统记录成长积分、成就徽章、解锁知识点和成长轨迹。积分使用事件去重机制，同一主题同一生成事件当天只奖励一次，避免重复点击刷分。长效记忆模块根据测评错题、掌握度和复习间隔估计遗忘风险，生成间隔重复卡片。

## 教师看板
教师看板提供资源审核列表、题库审核列表、班级知识点掌握热力图、常见问题排行、优秀资源沉淀和低置信度内容复核入口，体现系统可以服务教学管理，而不只是个人学习。

## 参赛演示模式
首页“一键演示闭环”会自动执行画像、知识图谱、资源包、学习路径、模拟测评和报告生成，并写入统一学习会话，适合现场快速展示系统完整能力。

## 后续优化方向
- 接入真实向量库或 embedding 服务，提高 RAG 检索的语义匹配能力。
- 进一步优化 PPTX 模板，使其更适合答辩展示和课堂使用。
- 接入真实语音合成、OCR 图片上传和音频转写能力，完善多模态资源生成。
- 增加教师审核流、班级学习数据看板和教学管理分析能力。
`
</script>

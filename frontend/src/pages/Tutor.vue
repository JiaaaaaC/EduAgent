<template>
  <div class="tutor-layout">
    <section class="panel">
      <div class="button-row" style="justify-content:space-between">
        <div>
          <span class="kicker">Multi-Agent Tutor</span>
          <h2>智能辅导</h2>
          <p class="muted">当前角色：{{ activeRole.label }}。系统会先回答你的问题，再补充例题、练习和下一步建议。</p>
        </div>
        <button class="btn ghost" @click="multiConsult" :disabled="loading">一键多角色会诊</button>
      </div>

      <div class="role-grid">
        <button
          v-for="role in roles"
          :key="role.value"
          class="role-card"
          :class="{ active: agentRole === role.value }"
          @click="agentRole = role.value"
        >
          <span>{{ role.icon }}</span>
          <strong>{{ role.label }}</strong>
          <small>{{ role.desc }}</small>
        </button>
      </div>

      <div class="mode-tabs">
        <button v-for="m in modes" :key="m.value" :class="{ active: mode === m.value }" @click="mode = m.value">{{ m.label }}</button>
      </div>

      <div class="messages">
        <div v-for="msg in messages" :key="msg.id" class="message" :class="msg.role">
          <strong>{{ msg.role === 'user' ? '学生提问' : msg.agent || 'EduAgent Tutor' }}</strong>
          <MarkdownBlock :content="msg.content" />
          <p v-if="msg.streaming && !msg.content" class="muted">正在流式生成回答，请稍候...</p>
          <div v-if="msg.sources" class="sources">
            <strong>依据来源</strong>
            <span v-for="s in msg.sources" :key="s">{{ s }}</span>
          </div>
        </div>
      </div>

      <div class="button-row tutor-input">
        <input v-model="question" @keyup.enter="send" :placeholder="`输入问题，例如：${defaultQuestion}`" />
        <button class="btn ghost" style="width:auto" @click="mockVoiceQuestion" :disabled="loading">语音提问</button>
        <button class="btn" style="width:auto" @click="send" :disabled="loading">{{ loading ? '思考中...' : '发送' }}</button>
      </div>
      <div v-if="voiceNotice" class="status-box"><span class="dot"></span>{{ voiceNotice }}</div>
    </section>

    <aside class="panel">
      <span class="kicker">Context</span>
      <h3>当前画像摘要</h3>
      <div class="info-list">
        <div><strong>主题</strong><br>{{ storeState.topic }}</div>
        <div><strong>基础</strong><br>{{ storeState.profile?.foundation_level || '中等' }}</div>
        <div><strong>偏好</strong><br>{{ preferenceText }}</div>
        <div><strong>阶段</strong><br>{{ currentStage }}</div>
      </div>

      <div class="status-box">
        <span class="dot"></span>
        离线模式基于内置知识模板、当前画像和知识库检索结果生成回答；接入讯飞星火、DeepSeek 或通义千问后，可增强开放式问题解答。
      </div>

      <div v-if="lastMeta" style="margin-top:16px">
        <p class="risk" v-if="lastMeta.risk_note">{{ lastMeta.risk_note }}</p>
        <p class="muted">{{ lastMeta.personalization }}</p>
        <p><span class="badge green">可信度 {{ Math.round(lastMeta.confidence * 100) }}%</span></p>
        <p class="muted"><strong>推荐练习：</strong>{{ lastMeta.recommended_exercise }}</p>
        <p class="muted"><strong>下一步：</strong>{{ lastMeta.next_step }}</p>
      </div>
    </aside>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../api/client'
import MarkdownBlock from '../components/MarkdownBlock.vue'
import { normalizeList, useLearningStore } from '../stores/learningStore'

const learningStore = useLearningStore()
const storeState = learningStore.state
const roles = [
  { value: 'explainer', label: '讲解导师', icon: '讲', desc: '先讲概念，再讲例子，再总结' },
  { value: 'examiner', label: '质疑考官', icon: '问', desc: '用追问检验是否真正理解' },
  { value: 'analyst', label: '错题分析师', icon: '诊', desc: '定位错因和底层知识漏洞' },
  { value: 'planner', label: '学习规划师', icon: '规', desc: '调整阶段目标和复习计划' },
  { value: 'companion', label: '心理陪伴师', icon: '励', desc: '降低焦虑并给出正向反馈' },
]
const modes = [
  { label: '直接讲解', value: 'direct' },
  { label: '苏格拉底启发', value: 'socratic' },
  { label: '错题诊断', value: 'diagnosis' }
]
const agentRole = ref('explainer')
const activeRole = computed(() => roles.find(role => role.value === agentRole.value) || roles[0])
const preferenceText = computed(() => normalizeList(storeState.resourcePreferences, ['知识图谱', '公式推导', '例题练习']).join('、'))
const defaultQuestion = computed(() => {
  const topic = storeState.topic || '当前主题'
  if (topic.includes('傅里叶')) return '傅里叶变换与拉普拉斯变换的区别是什么？'
  if (topic.includes('时序逻辑')) return '同步时序电路中状态什么时候更新？'
  if (topic.includes('支持向量机')) return '核函数为什么能处理非线性分类？'
  return `${topic}的核心原理是什么？`
})
const currentStage = computed(() => storeState.learningPath?.[1]?.name || storeState.topic || '当前阶段')
const question = ref(defaultQuestion.value)
const mode = ref('direct')
const loading = ref(false)
const voiceNotice = ref('')
const messages = ref([{ id: 1, role: 'ai', agent: 'EduAgent Tutor', content: '你好，我会先回答你的具体问题，再结合画像、知识库和薄弱点给出练习建议。你可以切换不同智能体角色，或使用一键多角色会诊。' }])
const lastMeta = ref(null)

function mockVoiceQuestion() {
  question.value = defaultQuestion.value
  voiceNotice.value = `当前为演示模式，Mock 已识别语音问题：${defaultQuestion.value}`
}

async function ask(multi = false) {
  if (!question.value.trim() || loading.value) return
  const asked = question.value
  const id = Date.now()
  messages.value.push({ id, role: 'user', content: asked })
  question.value = ''
  loading.value = true
  try {
    const aiMessage = { id: id + 1, role: 'ai', agent: multi ? '多智能体会诊' : activeRole.value.label, content: '正在连接模型并准备回答...', sources: [], streaming: true }
    messages.value.push(aiMessage)
    const payload = {
      user_id: 'demo-student',
      question: asked,
      mode: mode.value,
      stage: currentStage.value,
      agent_role: agentRole.value,
      multi_agent: multi
    }
    let streamedText = ''
    let res
    try {
      res = await api.tutorChatStream(payload, {
        onStatus: (message) => { if (!streamedText && message) aiMessage.content = message },
        onChunk: (text) => {
          if (!streamedText) aiMessage.content = ''
          streamedText += text
          aiMessage.content = streamedText
        }
      })
      res.answer = streamedText || res.answer || aiMessage.content
    } catch (streamError) {
      res = await api.tutorChat(payload)
      aiMessage.content = res.answer
    }
    aiMessage.streaming = false
    aiMessage.sources = res.sources
    lastMeta.value = res
    storeState.chatHistory.push({ question: asked, answer: res.answer, topic: storeState.topic, agent_role: agentRole.value })
    learningStore.addAchievement('完成一次智能辅导提问', 8)
    await learningStore.saveRemote(api)
  } catch (err) {
    messages.value.push({ id: id + 1, role: 'ai', agent: '系统提示', content: `后端服务暂不可用：${err.message || '请检查服务状态'}` })
  } finally {
    loading.value = false
  }
}

function send() {
  ask(false)
}

function multiConsult() {
  if (!question.value.trim()) question.value = defaultQuestion.value
  ask(true)
}

onMounted(async () => {
  await learningStore.hydrateRemote(api)
  question.value = defaultQuestion.value
})
</script>

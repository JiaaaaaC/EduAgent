import { reactive, toRaw } from 'vue'

const STORAGE_KEY = 'eduagent.learning.session'
const STATE_VERSION = 2

export const DEFAULT_LEARNING_REQUEST =
  '我是人工智能专业大二学生，正在学习机器学习，数学基础一般，代码能力中等，希望一周内掌握决策树和随机森林，喜欢图解、代码案例和练习题。'

const defaultGrowth = () => ({
  points: 0,
  badges: [],
  timeline: [],
  unlocked_knowledge: [],
  awardedEvents: []
})

function defaultMemoryPlan(topic = '傅里叶变换') {
  return [
    {
      id: 'memory-default-1',
      topic,
      mastery: 0.62,
      wrong_count: 1,
      last_review: new Date().toLocaleDateString(),
      next_review: '明天',
      retention: 0.58,
      risk: '中风险',
      method: '间隔重复 + 例题迁移',
      task: `复习 ${topic} 的核心概念，完成 1 道解释题和 1 道应用题。`
    }
  ]
}

export const defaultLearningState = () => ({
  stateVersion: STATE_VERSION,
  learningRequest: DEFAULT_LEARNING_REQUEST,
  topic: '傅里叶变换',
  course: '信号与系统',
  goal: '掌握傅里叶变换的定义、性质、典型例题和频域应用',
  profile: {},
  weakPoints: ['正变换公式', '常用变换对', '幅度谱与相位谱'],
  resourcePreferences: ['知识图谱', '公式推导', '例题练习'],
  resourcePackage: {},
  knowledgeGraph: { nodes: [], edges: [] },
  resources: [],
  agentStatus: [],
  learningPath: [],
  examQuestions: [],
  examResult: {},
  report: {},
  chatHistory: [],
  growth: defaultGrowth(),
  memoryPlan: defaultMemoryPlan('傅里叶变换'),
  lastUpdated: ''
})

export const state = reactive(defaultLearningState())

export function normalizeList(value, fallback = []) {
  if (Array.isArray(value)) return value.map(item => String(item).trim()).filter(Boolean)
  if (typeof value === 'string') {
    return value
      .split(/[\s,;\u3001\uff0c\uff1b]+/)
      .map(item => item.trim())
      .filter(Boolean)
  }
  if (value && typeof value === 'object') {
    if (Array.isArray(value.items)) return normalizeList(value.items, fallback)
    if (typeof value.value === 'string') return normalizeList(value.value, fallback)
    if (typeof value.text === 'string') return normalizeList(value.text, fallback)
  }
  return normalizeList(fallback, [])
}

function asArray(value, fallback = []) {
  return normalizeList(value, fallback)
}

function asObject(value, fallback = {}) {
  return value && typeof value === 'object' && !Array.isArray(value) ? value : fallback
}

function normalizeGraphNodes(nodes = []) {
  if (!Array.isArray(nodes)) return []
  return nodes
    .filter(node => node && typeof node === 'object' && !Array.isArray(node))
    .map((node, index) => {
      const id = String(node.id || node.graph_id || `node_${index + 1}`)
      const name = String(node.name || node.label_name || node.label || id)
      return {
        ...node,
        id,
        graph_id: node.graph_id || id,
        name,
        label_name: node.label_name || name,
        type: String(node.type || 'core'),
        key_points: normalizeList(node.key_points || node.keyPoints, []),
        pitfalls: normalizeList(node.pitfalls, [])
      }
    })
}

function normalizeGraphEdges(edges = [], nodes = []) {
  if (!Array.isArray(edges)) return []
  const nodeIds = new Set(nodes.map(node => node.id))
  return edges
    .filter(edge => edge && typeof edge === 'object' && !Array.isArray(edge))
    .map((edge, index) => ({
      ...edge,
      id: edge.id || `edge_${index + 1}`,
      source: String(edge.source || ''),
      target: String(edge.target || ''),
      relation: String(edge.relation || edge.label || edge.value || ''),
      description: String(edge.description || '')
    }))
    .filter(edge => nodeIds.has(edge.source) && nodeIds.has(edge.target) && edge.source !== edge.target)
}

function normalizeKnowledgeGraph(value = {}) {
  const graph = asObject(value, {})
  const nodes = normalizeGraphNodes(graph.nodes)
  let edges = normalizeGraphEdges(graph.edges || graph.links, nodes)
  if (!edges.length && nodes.length > 1) {
    const center = nodes.find(node => node.id === 'center') || nodes[0]
    edges = nodes
      .filter(node => node.id !== center.id)
      .slice(0, 12)
      .map((node, index) => ({
        id: `fallback_edge_${index + 1}`,
        source: center.id,
        target: node.id,
        relation: '关联',
        description: `${node.name} 与 ${center.name} 相关。`
      }))
  }
  return {
    ...graph,
    nodes,
    edges
  }
}

function fallbackLearningPath(topic = '傅里叶变换') {
  const isFourier = String(topic || '').includes('傅里叶')
  const titles = isFourier
    ? ['时域与频域基础', '傅里叶变换定义', '常用变换对', '傅里叶变换性质', '幅度谱与相位谱', '典型例题训练', 'FFT 实验实践', '综合测评与路径调整']
    : [`${topic}基础诊断`, '核心概念学习', '方法步骤掌握', '典型例题训练', '实验 / 实操训练', '综合测评与反馈']
  const descriptions = isFourier
    ? [
        '理解时域信号、频域表示和频谱分析的基本关系。',
        '掌握正变换、反变换公式及符号含义。',
        '掌握冲激函数、常数信号、指数衰减信号、矩形脉冲、正弦余弦信号的常用变换对。',
        '学习线性、时移、频移、尺度变换、卷积等性质。',
        '理解幅度谱和相位谱分别反映的信号特征。',
        '完成 e^{-at}u(t)、矩形脉冲、正弦信号等典型题。',
        '使用 Python 生成混合正弦信号，并分析频谱。',
        '根据测评结果调整薄弱点复习顺序。'
      ]
    : titles.map(title => `围绕${topic}完成“${title}”阶段学习，形成概念、方法、练习和反馈闭环。`)
  return titles.map((title, index) => {
    const description = descriptions[index] || descriptions[0]
    const resources = isFourier
      ? ['傅里叶变换学习讲义', '知识图谱', index >= 5 ? '典型例题与 FFT 实验材料' : '公式与变换对速查表']
      : [`${topic}个性化讲义`, '知识图谱', '专项练习']
    const tasks = isFourier
      ? [
          '用自己的话解释本阶段核心概念',
          index >= 5 ? '完成 1 道推导题或 Python 频谱实验' : '完成 2 道概念/公式小练习'
        ]
      : [`完成${topic}阶段练习`, '记录错题和疑问']
    const progress = index === 0 ? 35 : index === 1 ? 20 : 0
    const status = index === 0 ? '进行中' : '未开始'
    return {
      id: `S${index + 1}`,
      title,
      name: title,
      stageName: title,
      description,
      goal: description,
      objectives: [description, `掌握${title}中的关键方法`],
      core_content: [title, ...(isFourier && index === 3 ? ['线性', '时移', '卷积'] : [])],
      resources,
      tasks,
      assessment: index === titles.length - 1 ? '完成综合测评并生成学习报告' : '完成 3 道阶段检测题',
      check: index === titles.length - 1 ? '综合测评与反馈' : '3 道阶段检测题',
      duration: index === 0 ? '0.5天' : index >= 5 ? '1天' : '0.75天',
      progress,
      mastery: progress / 100,
      status,
      masteryRequirement: `掌握度达到 ${index < 2 ? 60 : 70}% 后进入下一阶段`,
      mastery_requirement: `掌握度达到 ${index < 2 ? 60 : 70}% 后进入下一阶段`
    }
  })
}

export function normalizeLearningPath(value, topic = state.topic) {
  const list = Array.isArray(value) ? value : []
  const isFourier = String(topic || '').includes('傅里叶')
  if (!list.length || (isFourier && list.length < 6)) return fallbackLearningPath(topic)
  return list.map((stage, index) => {
    const raw = asObject(stage, {})
    const fallback = fallbackLearningPath(topic)[index] || fallbackLearningPath(topic)[0]
    const title = raw.title || raw.name || raw.stageName || raw.stage_name || fallback.title || `${topic}阶段 ${index + 1}`
    const description = raw.description || raw.goal || raw.summary || fallback.description || `学习${topic}的阶段内容。`
    const resources = normalizeList(raw.resources || raw.recommended_resources || raw.resource_list, fallback.resources)
    const tasks = normalizeList(raw.tasks || raw.task || raw.detection_tasks, fallback.tasks)
    const objectives = normalizeList(raw.objectives || raw.goals || raw.core_content, fallback.objectives)
    const assessment = raw.assessment || raw.check || raw.detect || fallback.assessment || '完成阶段检测题'
    const progress = Number.isFinite(Number(raw.progress))
      ? Number(raw.progress)
      : Number.isFinite(Number(raw.mastery))
        ? Math.round(Number(raw.mastery) * 100)
        : fallback.progress
    const mastery = Number.isFinite(Number(raw.mastery)) ? Number(raw.mastery) : Math.max(0, Math.min(1, progress / 100))
    const masteryRequirement = raw.masteryRequirement || raw.mastery_requirement || fallback.masteryRequirement || '达到阶段要求'
    return {
      ...raw,
      id: raw.id || `S${index + 1}`,
      title,
      name: title,
      stageName: title,
      description,
      goal: description,
      objectives,
      core_content: normalizeList(raw.core_content, objectives),
      resources,
      tasks,
      assessment,
      check: assessment,
      duration: raw.duration || fallback.duration || '1天',
      progress: Math.max(0, Math.min(100, progress || 0)),
      mastery,
      status: raw.status || fallback.status || '未开始',
      masteryRequirement,
      mastery_requirement: masteryRequirement
    }
  })
}

function normalizeMemoryPlan(value, topic) {
  if (Array.isArray(value) && value.length) return value
  if (value && typeof value === 'object') {
    const merged = [
      ...asArray(value.reviewCards, []),
      ...asArray(value.riskPoints, []),
      ...asArray(value.schedule, [])
    ]
    if (merged.length) return merged
  }
  return defaultMemoryPlan(topic)
}

function normalizeGrowth(growth = {}) {
  const awarded = Array.isArray(growth.awardedEvents || growth.awarded_events)
    ? (growth.awardedEvents || growth.awarded_events)
    : []
  const awardedKeys = new Set()
  const awardedEvents = awarded.filter(item => {
    if (!item?.eventKey || awardedKeys.has(item.eventKey)) return false
    awardedKeys.add(item.eventKey)
    return true
  }).slice(-120)
  const timelineKeys = new Set()
  const timeline = (Array.isArray(growth.timeline) ? growth.timeline : []).filter(item => {
    const key = item.eventKey || `${item.eventType || item.event}:${item.topic || ''}:${String(item.time || '').slice(0, 10)}`
    if (timelineKeys.has(key)) return false
    timelineKeys.add(key)
    return true
  }).slice(-10)
  return {
    ...defaultGrowth(),
    ...growth,
    points: Number(growth.points || 0),
    badges: Array.isArray(growth.badges) ? growth.badges : [],
    timeline,
    unlocked_knowledge: Array.isArray(growth.unlocked_knowledge) ? growth.unlocked_knowledge : [],
    awardedEvents
  }
}

function normalizeSession(payload = {}) {
  const defaults = defaultLearningState()
  const profile = asObject(payload.profile || state.profile, {})
  const topic = payload.topic || payload.currentTopic || profile.topic || state.topic || defaults.topic
  return {
    learningRequest: payload.learning_request || payload.learningRequest || state.learningRequest || defaults.learningRequest,
    topic,
    course: payload.course || payload.currentCourse || profile.course || state.course || defaults.course,
    goal: payload.goal || payload.currentGoal || profile.goal || state.goal || defaults.goal,
    profile,
    weakPoints: normalizeList(payload.weak_points || payload.weakPoints || profile.weak_points, normalizeList(state.weakPoints, defaults.weakPoints)),
    resourcePreferences: normalizeList(payload.resource_preferences || payload.resourcePreferences || profile.resource_preference, normalizeList(state.resourcePreferences, defaults.resourcePreferences)),
    resourcePackage: asObject(payload.resource_package || payload.resourcePackage || state.resourcePackage, {}),
    knowledgeGraph: normalizeKnowledgeGraph(payload.knowledge_graph || payload.knowledgeGraph || payload.resource_package?.knowledge_graph || state.knowledgeGraph),
    resources: asArray(payload.resources, asArray(state.resources, [])),
    agentStatus: asArray(payload.agent_status || payload.agentStatus, asArray(state.agentStatus, [])),
    learningPath: normalizeLearningPath(payload.learning_path || payload.learningPath || state.learningPath, topic),
    examQuestions: asArray(payload.exam_questions || payload.examQuestions, asArray(state.examQuestions, [])),
    examResult: asObject(payload.exam_result || payload.examResult || state.examResult, {}),
    report: asObject(payload.report || state.report, {}),
    chatHistory: asArray(payload.chat_history || payload.chatHistory, asArray(state.chatHistory, [])),
    growth: normalizeGrowth(payload.growth || state.growth),
    memoryPlan: normalizeMemoryPlan(payload.memory_plan || payload.memoryPlan || state.memoryPlan, topic),
    lastUpdated: payload.updated_at || payload.lastUpdated || new Date().toISOString()
  }
}

function applySession(payload = {}) {
  Object.assign(state, normalizeSession(payload))
  persistLocal()
  return state
}

function toBackendPayload() {
  state.weakPoints = normalizeList(state.weakPoints, defaultLearningState().weakPoints)
  state.resourcePreferences = normalizeList(state.resourcePreferences, defaultLearningState().resourcePreferences)
  state.learningPath = normalizeLearningPath(state.learningPath, state.topic)
  state.knowledgeGraph = normalizeKnowledgeGraph(state.knowledgeGraph)
  state.growth = normalizeGrowth(state.growth)
  return {
    state_version: STATE_VERSION,
    learning_request: state.learningRequest,
    topic: state.topic,
    course: state.course,
    goal: state.goal,
    profile: toRaw(state.profile),
    weak_points: normalizeList(toRaw(state.weakPoints), defaultLearningState().weakPoints),
    resource_preferences: normalizeList(toRaw(state.resourcePreferences), defaultLearningState().resourcePreferences),
    resource_package: toRaw(state.resourcePackage),
    knowledge_graph: toRaw(state.knowledgeGraph),
    resources: toRaw(state.resources),
    agent_status: toRaw(state.agentStatus),
    learning_path: toRaw(state.learningPath),
    exam_questions: toRaw(state.examQuestions),
    exam_result: toRaw(state.examResult),
    report: toRaw(state.report),
    chat_history: toRaw(state.chatHistory),
    growth: toRaw(state.growth),
    memory_plan: toRaw(state.memoryPlan),
    updated_at: new Date().toISOString()
  }
}

function persistLocal() {
  try {
    state.lastUpdated = new Date().toISOString()
    localStorage.setItem(STORAGE_KEY, JSON.stringify(toBackendPayload()))
  } catch (error) {
    console.warn('[learningStore] persist local failed', error)
    window.__EDUAGENT_LAST_ERROR__ = {
      type: 'localStorage',
      info: 'persistLocal',
      message: error?.message || String(error),
      time: new Date().toLocaleString()
    }
  }
}

function hydrateLocal() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) applySession(JSON.parse(raw))
    else Object.assign(state, normalizeSession(defaultLearningState()))
  } catch (error) {
    console.warn('[learningStore] local session corrupted, reset to demo state', error)
    try { localStorage.removeItem(STORAGE_KEY) } catch {}
    Object.assign(state, normalizeSession(defaultLearningState()))
    persistLocal()
  }
}

async function hydrateRemote(api) {
  hydrateLocal()
  try {
    const session = await api.sessionCurrent()
    const remoteTime = Date.parse(session.updated_at || session.lastUpdated || '')
    const localTime = Date.parse(state.lastUpdated || '')
    if (!localTime || !remoteTime || remoteTime >= localTime) {
      applySession(session)
    } else {
      persistLocal()
      api.sessionSave(toBackendPayload()).catch(() => {})
    }
  } catch {
    persistLocal()
  }
  return state
}

async function saveRemote(api) {
  persistLocal()
  try {
    await api.sessionSave(toBackendPayload())
  } catch {
    // 后端暂不可用时，localStorage 仍保留完整演示状态。
  }
}

async function resetRemote(api) {
  try {
    const session = await api.sessionReset()
    applySession(session)
  } catch {
    applySession({})
  }
  return state
}

function todayKey() {
  return new Date().toISOString().slice(0, 10)
}

const eventLabels = {
  profile_generate: '生成学习画像',
  resource_generate: '生成学习资源包',
  graph_generate: '生成知识图谱',
  path_regenerate: '重新生成学习路径',
  report_generate: '生成学习报告',
  exam_submit: '完成在线测评',
  stage_complete: '完成学习阶段',
  resource_export: '导出完整资源包',
  narration_export: '导出讲解稿',
  knowledge_upload: '上传并索引课程资料',
  memory_review: '完成知识点复习',
  tutor_question: '完成一次智能辅导提问'
}

const generateEvents = new Set(['profile_generate', 'resource_generate', 'graph_generate', 'path_regenerate', 'report_generate'])

function awardPoints(eventType, topic = state.topic, points = 10, options = {}) {
  const growth = normalizeGrowth(state.growth)
  const normalizedTopic = topic || state.topic || '当前主题'
  const datePart = options.oncePerDay === false ? 'once' : todayKey()
  const eventKey = options.eventKey || `${eventType}:${normalizedTopic}:${datePart}`
  const isGenerateEvent = options.category === 'generate' || generateEvents.has(eventType)
  const alreadyAwarded = growth.awardedEvents.some(item => item.eventKey === eventKey)

  if ((isGenerateEvent || options.oncePerDay) && alreadyAwarded) {
    state.growth = growth
    persistLocal()
    return {
      awarded: false,
      points: 0,
      eventKey,
      message: `${eventLabels[eventType] || '学习行为'}已记录，本次不重复增加积分。`
    }
  }

  const finalPoints = Number(points || 0)
  growth.points += finalPoints
  const eventLabel = options.label || eventLabels[eventType] || '持续学习'
  const timelineItem = {
    time: new Date().toLocaleString(),
    event: `${eventLabel}：${normalizedTopic}`,
    points: finalPoints,
    eventKey,
    eventType,
    topic: normalizedTopic
  }
  growth.timeline = [...growth.timeline, timelineItem].slice(-10)
  growth.awardedEvents = [
    ...growth.awardedEvents,
    { eventKey, eventType, topic: normalizedTopic, points: finalPoints, awardedAt: timelineItem.time }
  ].slice(-120)
  const badge = options.badge || (
    eventType.includes('exam') ? '完成一次测评'
      : eventType.includes('path') ? '完成路径规划'
        : eventType.includes('resource') ? '生成资源包'
          : eventType.includes('graph') ? '生成知识图谱'
            : eventType.includes('memory') ? '完成一次复习'
              : '持续学习'
  )
  growth.badges = Array.from(new Set([...growth.badges, badge]))
  const weakPoints = normalizeList(state.weakPoints, [normalizedTopic])
  const unlocked = weakPoints.length ? weakPoints.slice(0, 2) : [normalizedTopic]
  growth.unlocked_knowledge = Array.from(new Set([...growth.unlocked_knowledge, ...unlocked]))
  state.growth = growth
  persistLocal()
  return { awarded: true, points: finalPoints, eventKey, message: `+${finalPoints} 成长积分：${eventLabel}` }
}

function addAchievement(event, points = 10, options = {}) {
  return awardPoints(options.eventType || 'general_learning', options.topic || state.topic, points, {
    ...options,
    label: event,
    oncePerDay: options.oncePerDay ?? false,
    category: options.category || 'completion'
  })
}

function setLearningRequest(text) {
  state.learningRequest = text
  persistLocal()
}

function setTopic(topic) {
  state.topic = topic || state.topic
  persistLocal()
}

function setProfileResponse(response, learningRequest = state.learningRequest) {
  const profile = response.profile || response
  const weakPoints = normalizeList(profile.weak_points || response.weak_points, [])
  const resourcePreferences = normalizeList(profile.resource_preference || response.resource_preferences, [])
  profile.weak_points = weakPoints
  profile.resource_preference = resourcePreferences
  state.profile = profile
  state.learningRequest = learningRequest
  state.topic = profile.topic || response.topic || state.topic
  state.course = profile.course || response.course || state.course
  state.goal = profile.goal || response.goal || state.goal
  state.weakPoints = weakPoints
  state.resourcePreferences = resourcePreferences
  state.resourcePackage = {}
  state.knowledgeGraph = {}
  state.resources = []
  state.learningPath = []
  state.examQuestions = []
  state.examResult = {}
  state.report = {}
  awardPoints('profile_generate', state.topic, 20, { category: 'generate' })
  persistLocal()
}

function setResourceResult(response) {
  state.topic = response.topic || state.topic
  state.resourcePackage = response.resource_package || state.resourcePackage
  if (state.resourcePackage?.profile_summary?.["资源偏好"]) {
    state.resourcePackage.profile_summary["资源偏好"] = normalizeList(state.resourcePackage.profile_summary["资源偏好"], state.resourcePreferences).join("、")
  }
  state.knowledgeGraph = response.knowledge_graph || response.resource_package?.knowledge_graph || state.knowledgeGraph
  state.resources = response.resources || []
  state.agentStatus = response.agent_status || []
  state.learningPath = normalizeLearningPath(response.path || response.resource_package?.learning_path || state.learningPath, state.topic)
  awardPoints('resource_generate', state.topic, 30, { category: 'generate' })
  persistLocal()
}

function setPath(path, topic = state.topic) {
  state.topic = topic || state.topic
  state.learningPath = normalizeLearningPath(path, state.topic)
  persistLocal()
}

function setKnowledgeGraph(graph, topic = state.topic) {
  state.topic = topic || graph?.topic || state.topic
  state.knowledgeGraph = normalizeKnowledgeGraph(graph || {})
  persistLocal()
}

function setExamQuestions(questions, topic = state.topic) {
  state.topic = topic || state.topic
  state.examQuestions = Array.isArray(questions) ? questions : []
  state.examResult = {}
  persistLocal()
}

function setExamResult(result) {
  state.topic = result.topic || state.topic
  state.examResult = result || {}
  state.report = {}
  const score = Number(result.score_percent || 0)
  const points = Math.max(30, Math.min(60, Math.round(30 + score * 0.3)))
  awardPoints('exam_submit', state.topic, points, { oncePerDay: true, badge: '完成一次测评' })
  updateMemoryFromExam(result)
  persistLocal()
}

function setReport(report) {
  state.topic = report.topic || state.topic
  state.report = report || {}
  if (report.memory_plan) state.memoryPlan = normalizeMemoryPlan(report.memory_plan, state.topic)
  persistLocal()
}

function updateMemoryFromExam(result = state.examResult) {
  const details = result.details || []
  const topics = details.length
    ? details.map(item => ({ name: item.topic || state.topic, correct: item.correct }))
    : normalizeList(state.weakPoints, [state.topic]).map(name => ({ name, correct: false }))
  const grouped = {}
  for (const item of topics) {
    grouped[item.name] ||= { total: 0, wrong: 0 }
    grouped[item.name].total += 1
    if (!item.correct) grouped[item.name].wrong += 1
  }
  state.memoryPlan = Object.entries(grouped).map(([name, stat], index) => {
    const mastery = Math.max(0.25, 1 - stat.wrong / Math.max(stat.total, 1))
    const interval = mastery > 0.75 ? 5 : mastery > 0.45 ? 2 : 1
    const retention = Number((mastery * Math.exp(-1 / interval)).toFixed(2))
    return {
      id: `memory-${index}`,
      topic: name,
      mastery,
      wrong_count: stat.wrong,
      last_review: new Date().toLocaleDateString(),
      next_review: `${interval} 天后`,
      retention,
      risk: retention > 0.75 ? '低风险' : retention > 0.45 ? '中风险' : '高风险',
      method: stat.wrong ? '间隔重复 + 错题归因' : '联想记忆 + 例题迁移',
      task: `复习 ${name}，完成 1 道解释题和 1 道应用题`
    }
  })
  persistLocal()
}

export function useLearningStore() {
  return {
    state,
    hydrateLocal,
    hydrateRemote,
    saveRemote,
    resetRemote,
    applySession,
    setLearningRequest,
    setTopic,
    setProfileResponse,
    setResourceResult,
    setKnowledgeGraph,
    setPath,
    setExamQuestions,
    setExamResult,
    setReport,
    addAchievement,
    awardPoints,
    updateMemoryFromExam,
    toBackendPayload,
  }
}

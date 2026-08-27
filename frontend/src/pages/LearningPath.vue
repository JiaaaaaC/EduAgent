<template>
  <div class="grid two">
    <section class="panel">
      <div class="button-row" style="justify-content:space-between; align-items:flex-start">
        <div>
          <span class="kicker">Adaptive Learning Path</span>
          <h2>个性化学习路径</h2>
          <p class="muted">
            根据当前主题、学习画像、薄弱点、资源偏好和测评结果重新规划路径。
            当前主题：<strong>{{ storeState.topic }}</strong>
          </p>
        </div>
        <button class="btn primary-action-button" @click="generate" :disabled="loading">
          {{ loading ? '重新生成中...' : '重新生成路径' }}
        </button>
      </div>

      <div v-if="notice" class="status-box"><span class="dot"></span>{{ notice }}</div>
      <div v-if="error" class="alert">{{ error }}</div>

      <div class="stat-grid" style="margin:16px 0">
        <div class="stat-card">
          <span class="badge green">阶段完成</span>
          <strong>{{ completedCount }} / {{ path.length || 0 }}</strong>
          <p class="muted">学习路径进度</p>
        </div>
        <div class="stat-card">
          <span class="badge purple">成长积分</span>
          <strong>{{ storeState.growth?.points || 0 }}</strong>
          <p class="muted">重复生成不会刷分</p>
        </div>
        <div class="stat-card">
          <span class="badge amber">薄弱点</span>
          <strong>{{ weakPointCount }}</strong>
          <p class="muted">{{ weakPointSummary }}</p>
        </div>
      </div>

      <div class="timeline">
        <article
          v-for="(stage, index) in path"
          :key="stage.id || stage.name"
          class="stage-card clickable-stage"
          :class="{ active: selectedStage === stage }"
          role="button"
          tabindex="0"
          @click="openStage(stage, index)"
          @keydown.enter.prevent="openStage(stage, index)"
        >
          <div class="stage-index">S{{ index + 1 }}</div>
          <div>
            <div class="button-row">
              <h3 style="margin:0">{{ stage.title || stage.name || stage.stageName }}</h3>
              <span class="badge" :class="statusClass(stage.status)">{{ stage.status || '未开始' }}</span>
            </div>
            <p class="muted">{{ stage.description || stage.goal }}</p>
            <div class="button-row">
              <span v-for="item in (stage.objectives || stage.core_content || [])" :key="item" class="tag">{{ item }}</span>
            </div>
            <div class="button-row">
              <span v-for="item in (stage.resources || [])" :key="item" class="tag">{{ item }}</span>
            </div>
            <div class="button-row">
              <span v-for="item in (stage.tasks || [])" :key="item" class="tag">{{ item }}</span>
            </div>
            <p class="muted">
              检测：{{ stage.assessment || stage.check }}；要求：{{ stage.masteryRequirement || stage.mastery_requirement || '达到阶段要求' }}
            </p>
            <button class="stage-detail-link" @click.stop="openStage(stage, index)">查看阶段知识点</button>
          </div>
          <div>
            <strong>{{ stage.duration }}</strong>
            <div class="progress" style="margin:10px 0">
              <span :style="{ width: `${Number(stage.progress ?? Number(stage.mastery || 0) * 100)}%` }"></span>
            </div>
            <small>{{ stage.progress != null ? `${Math.round(stage.progress)}%` : stage.mastery ? `${Math.round(stage.mastery * 100)}%` : '待评估' }}</small>
          </div>
        </article>
      </div>
    </section>

    <aside class="panel">
      <span class="kicker">Dynamic Adjustment</span>
      <h3>路径动态调整建议</h3>
      <p class="risk">
        检测到“{{ firstWeakPoint }}”需要重点巩固，
        建议先完成专项练习，再进入综合迁移任务。
      </p>
      <div class="mastery-list">
        <div v-for="item in tips" :key="item">
          <span class="badge green">建议</span>
          <p class="muted">{{ item }}</p>
        </div>
      </div>
      <button class="btn secondary-action-button" style="margin-top:12px" @click="markStage" :disabled="loading || !path.length">
        模拟完成当前阶段
      </button>

      <h3 style="margin-top:18px">成长轨迹</h3>
      <div class="mastery-list">
        <div v-for="item in recentTimeline" :key="item.time + item.event">
          <span class="badge purple">+{{ item.points }}</span>
          <p class="muted">{{ item.event }}<br />{{ item.time }}</p>
        </div>
      </div>
      <p v-if="!recentTimeline.length" class="muted">完成测评、阶段任务或导出资源后，这里会记录学习积累。</p>
    </aside>
  </div>

  <div v-if="selectedStage" class="modal-mask" @click.self="closeStage">
    <div class="modal stage-detail-modal">
      <div class="stage-detail-head">
        <div>
          <span class="kicker">Stage Knowledge</span>
          <h2>{{ stageTitle(selectedStage, selectedStageIndex) }}</h2>
          <p class="muted">
            当前主题：<strong>{{ storeState.topic }}</strong>。以下知识点来自当前学习路径阶段，会随主题和路径重新生成而变化。
          </p>
        </div>
        <button class="btn secondary-action-button" @click="closeStage">关闭</button>
      </div>

      <div class="stage-overview-grid">
        <div class="stage-overview-card">
          <span class="badge green">阶段目标</span>
          <p>{{ selectedStage.description || selectedStage.goal }}</p>
        </div>
        <div class="stage-overview-card">
          <span class="badge purple">检测要求</span>
          <p>{{ selectedStage.assessment || selectedStage.check || '完成阶段检测任务' }}</p>
        </div>
        <div class="stage-overview-card">
          <span class="badge amber">推荐资源</span>
          <p>{{ stageItems(selectedStage, ['resources']).slice(0, 3).join('、') || '个性化讲义、例题与练习' }}</p>
        </div>
      </div>

      <div class="knowledge-grid">
        <article v-for="item in selectedKnowledge" :key="item.name" class="knowledge-card">
          <div class="button-row" style="justify-content:space-between; align-items:flex-start">
            <h3>{{ item.name }}</h3>
            <span class="badge">{{ item.type }}</span>
          </div>
          <p>{{ item.explanation }}</p>
          <div>
            <strong>学习重点</strong>
            <ul>
              <li v-for="point in item.focus" :key="point">{{ point }}</li>
            </ul>
          </div>
          <div class="soft-warning">
            <strong>易错提醒：</strong>{{ item.pitfall }}
          </div>
          <p class="muted"><strong>推荐练习：</strong>{{ item.practice }}</p>
        </article>
      </div>

      <div class="stage-task-strip">
        <div>
          <span class="badge green">阶段任务</span>
          <div class="button-row" style="margin-top:10px">
            <span v-for="task in stageItems(selectedStage, ['tasks'])" :key="task" class="tag">{{ task }}</span>
          </div>
        </div>
        <div>
          <span class="badge purple">关联薄弱点</span>
          <div class="button-row" style="margin-top:10px">
            <span v-for="weak in safeWeakPoints.slice(0, 4)" :key="weak" class="tag">{{ weak }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../api/client'
import { normalizeLearningPath, normalizeList, useLearningStore } from '../stores/learningStore'

const learningStore = useLearningStore()
const storeState = learningStore.state
const path = ref(normalizeLearningPath(storeState.learningPath, storeState.topic))
const loading = ref(false)
const error = ref('')
const notice = ref('')
const tips = ref([])
const selectedStage = ref(null)
const selectedStageIndex = ref(0)
const safeWeakPoints = computed(() => normalizeList(storeState.weakPoints, ['当前薄弱点']))
const safeResourcePreferences = computed(() => normalizeList(storeState.resourcePreferences, ['图解', '例题', '练习题']))
const weakPointCount = computed(() => safeWeakPoints.value.length)
const weakPointSummary = computed(() => safeWeakPoints.value.slice(0, 2).join('、') || '暂无')
const firstWeakPoint = computed(() => safeWeakPoints.value[0] || '当前薄弱点')

const knowledgeRules = [
  {
    match: ['总体参数', '样本统计量'],
    type: '基础概念',
    explanation: '总体参数描述总体真实特征，样本统计量由样本计算得到。假设检验的核心就是用样本统计量判断总体参数是否支持原假设。',
    focus: ['区分总体均值、比例、方差等参数', '理解样本均值和样本比例只是估计值', '知道抽样误差会影响检验结论'],
    pitfall: '不要把样本统计量直接当作总体真实值，检验结论必须考虑抽样波动。',
    practice: '给出一个研究问题，写出总体参数和可观测的样本统计量。'
  },
  {
    match: ['抽样分布', '标准误'],
    type: '核心知识',
    explanation: '抽样分布描述统计量在重复抽样下可能出现的分布，标准误衡量统计量的波动大小，是计算检验统计量的重要依据。',
    focus: ['理解样本量越大标准误通常越小', '知道标准误与标准差不同', '能解释为什么需要抽样分布做显著性判断'],
    pitfall: '不要把标准误写成样本标准差；标准误描述统计量的波动，而不是单个观测值的离散程度。',
    practice: '说明样本量从 25 增加到 100 时，均值标准误会如何变化。'
  },
  {
    match: ['原假设', '备择假设', 'H0', 'H1'],
    type: '假设表达',
    explanation: '原假设 H0 通常表示“无差异、无效果或等于某个值”，备择假设 H1 表示研究者希望检验的差异或方向。',
    focus: ['能根据问题写出 H0 和 H1', '区分单侧检验与双侧检验', '保持参数符号和文字解释一致'],
    pitfall: '不要把想证明的结论随意写成 H0；多数场景下 H0 是被检验、被尝试拒绝的基准说法。',
    practice: '把“新方法是否提高平均成绩”改写为一组单侧检验假设。'
  },
  {
    match: ['P 值', '检验统计量', 'z 检验', 't 检验'],
    type: '方法步骤',
    explanation: '检验统计量把样本差异标准化，P 值表示在原假设成立时，观察到当前或更极端结果的概率。',
    focus: ['根据样本量、总体方差是否已知选择统计量', '用 P 值与显著性水平比较', '用自然语言解释统计决策'],
    pitfall: 'P 值不是原假设为真的概率，也不是结果重要性的大小。',
    practice: '给定 P=0.032、α=0.05，写出是否拒绝 H0 以及结论表述。'
  },
  {
    match: ['时域', '频域', '傅里叶'],
    type: '概念转换',
    explanation: '傅里叶变换把信号从时域表示转换到频域表示，用不同频率成分解释信号结构。',
    focus: ['理解时域波形与频域谱线的对应关系', '掌握正变换和反变换的用途', '能解释频谱中的主频信息'],
    pitfall: '不要只背公式而忽略频域含义；幅度谱和相位谱表达的是不同信息。',
    practice: '画出一个混合正弦信号，并指出频域中会出现哪些主频。'
  },
  {
    match: ['卡诺图', '逻辑函数', '真值表'],
    type: '设计方法',
    explanation: '组合逻辑设计通常从输入输出关系出发，列真值表、写逻辑函数，再通过卡诺图或代数方法化简。',
    focus: ['会列完整真值表', '理解最小项编号', '掌握相邻项合并规则'],
    pitfall: '卡诺图圈组数量必须是 2 的幂，边界和四角也可能相邻。',
    practice: '将一个三变量逻辑函数填入卡诺图并写出最简与或式。'
  },
  {
    match: ['支持向量', '间隔', '核函数', '软间隔'],
    type: '模型原理',
    explanation: '支持向量机通过最大化分类间隔寻找决策边界，核函数用于处理非线性可分问题，软间隔允许少量误分以提升泛化能力。',
    focus: ['理解支持向量决定边界', '区分线性核和 RBF 核', '知道 C 参数如何影响间隔和误分'],
    pitfall: '不要把核函数理解为显式升维代码；它通常通过内积形式隐式完成映射。',
    practice: '比较 C 较大和较小时 SVM 分类边界的变化。'
  }
]

const selectedKnowledge = computed(() => {
  if (!selectedStage.value) return []
  return buildStageKnowledge(selectedStage.value, selectedStageIndex.value)
})

function fallbackPath(topic = storeState.topic || '傅里叶变换') {
  return [
    { id: 'fallback-1', name: `${topic}基础诊断`, goal: `确认 ${topic} 的前置概念和符号基础`, core_content: ['基础概念', '符号含义'], resources: ['概念速览', '诊断题'], check: '完成 5 道基础题', duration: '25 分钟', mastery: 0.55, mastery_requirement: '达到 60%', status: '进行中' },
    { id: 'fallback-2', name: '核心概念学习', goal: `理解 ${topic} 的核心原理和关键结构`, core_content: ['定义', '核心方法', '适用条件'], resources: ['个性化讲义', '知识图谱'], check: '完成概念解释题', duration: '45 分钟', mastery: 0.48, mastery_requirement: '达到 70%', status: '未开始' },
    { id: 'fallback-3', name: '方法步骤掌握', goal: '通过例题掌握推导、计算或设计步骤', core_content: ['例题拆解', '步骤归纳'], resources: ['典型例题', '答案解析'], check: '完成 2 道迁移题', duration: '60 分钟', mastery: 0.42, mastery_requirement: '达到 75%', status: '未开始' },
    { id: 'fallback-4', name: '实验 / 实操训练', goal: `把 ${topic} 用到实验、代码或课程任务中`, core_content: ['实验任务', '结果分析'], resources: ['实验案例', '实践项目'], check: '提交实验记录', duration: '90 分钟', mastery: 0.36, mastery_requirement: '达到 70%', status: '未开始' },
    { id: 'fallback-5', name: '综合测评与反馈', goal: '根据测评结果调整资源和复习计划', core_content: ['在线测评', '错题归因'], resources: ['综合测试', '学习报告'], check: '生成学习报告', duration: '35 分钟', mastery: 0.3, mastery_requirement: '形成下一步计划', status: '未开始' }
  ]
}

const completedCount = computed(() => path.value.filter(stage => String(stage.status || '').includes('完成')).length)
const recentTimeline = computed(() => (storeState.growth?.timeline || []).slice(-4).reverse())

function stageTitle(stage, index = 0) {
  return stage?.title || stage?.name || stage?.stageName || stage?.stage_name || `阶段 ${index + 1}`
}

function stageItems(stage, keys = [], fallback = []) {
  for (const key of keys) {
    const items = normalizeList(stage?.[key], [])
    if (items.length) return items
  }
  return normalizeList(fallback, [])
}

function openStage(stage, index) {
  selectedStage.value = stage
  selectedStageIndex.value = index
}

function closeStage() {
  selectedStage.value = null
}

function inferKnowledgeType(name, stageName) {
  const text = `${name} ${stageName}`
  if (/公式|统计量|P 值|P值|函数|定律|变换|分布/.test(text)) return '公式 / 规则'
  if (/实验|代码|Python|仿真|软件|实现/.test(text)) return '实验实践'
  if (/易错|错误|拒绝域|风险|条件/.test(text)) return '易错点'
  if (/方法|步骤|检验|化简|设计/.test(text)) return '方法步骤'
  return '核心知识'
}

function findKnowledgeRule(topic, stageName, name) {
  const text = `${topic} ${stageName} ${name}`
  return knowledgeRules.find(rule => rule.match.some(keyword => text.includes(keyword)))
}

function buildKnowledgeItem(name, stage, index) {
  const topic = storeState.topic || '当前主题'
  const title = stageTitle(stage, selectedStageIndex.value)
  const rule = findKnowledgeRule(topic, title, name)
  const focus = rule?.focus || stageItems(stage, ['objectives', 'core_content'], [
    `理解 ${name} 在“${title}”阶段中的作用`,
    `掌握 ${name} 与 ${topic} 的关系`,
    `能用 ${name} 解决一个小题或实验任务`
  ]).slice(0, 3)
  const tasks = stageItems(stage, ['tasks'], [`完成一道 ${name} 相关练习`])
  return {
    name,
    type: rule?.type || inferKnowledgeType(name, title),
    explanation: rule?.explanation || `${name} 是“${title}”阶段理解 ${topic} 的关键知识点。学习时要把它放回当前主题的问题场景中，明确它解决什么问题、依赖什么条件，以及如何在例题或实验中使用。`,
    focus,
    pitfall: rule?.pitfall || `不要只记住“${name}”的名称，要同时说明它的适用条件、常见限制，以及它和 ${topic} 中其他概念的关系。`,
    practice: rule?.practice || tasks[index % tasks.length] || `围绕 ${name} 完成一道解释题或应用题。`
  }
}

function buildStageKnowledge(stage, index) {
  const title = stageTitle(stage, index)
  const base = [
    ...stageItems(stage, ['knowledge_points', 'core_content']),
    ...stageItems(stage, ['objectives']),
    ...stageItems(stage, ['prerequisites'])
  ]
  const filtered = Array.from(new Set(base))
    .map(item => String(item).trim())
    .filter(item => item && item.length <= 32)
    .slice(0, 8)
  const names = filtered.length ? filtered : [title, ...(safeWeakPoints.value || []).slice(0, 3)]
  return names.map((name, itemIndex) => buildKnowledgeItem(name, stage, itemIndex))
}

function refreshTips() {
  const weak = safeWeakPoints.value.length ? safeWeakPoints.value : ['当前薄弱点']
  tips.value = [
    `先复习 ${weak[0]} 的概念、公式或结构条件`,
    `围绕 ${storeState.topic} 完成 3 道专项练习`,
    `完成一个 ${storeState.topic} 例题、实验或实操任务`,
    '通过测评后再进入综合迁移任务'
  ]
}

function statusClass(status = '') {
  if (status.includes('完成')) return 'green'
  if (status.includes('进行')) return 'amber'
  return 'purple'
}

async function load() {
  await learningStore.hydrateRemote(api)
  path.value = normalizeLearningPath(storeState.learningPath, storeState.topic)
  refreshTips()
  if (!path.value.length) await generate()
}

async function generate() {
  if (loading.value) return
  loading.value = true
  error.value = ''
  notice.value = '正在重新生成路径...'
  try {
    const payload = {
      user_id: 'demo-student',
      topic: storeState.topic,
      course: storeState.course,
      goal: storeState.goal || `掌握${storeState.topic}`,
      profile: storeState.profile,
      weak_points: safeWeakPoints.value,
      exam_result: storeState.examResult || {},
      resource_preferences: safeResourcePreferences.value
    }
    let res
    try {
      res = await api.generatePathStream(payload, {
        onStatus: (message) => { if (message) notice.value = message },
        onPreview: (message) => { if (message) notice.value = message },
        onProgress: (value, data) => {
          const message = data?.message || notice.value || '正在重新生成路径...'
          notice.value = `${message} ${Math.round(Number(value) || 0)}%`
        }
      })
    } catch (streamError) {
      res = await api.generatePath(payload)
    }
    path.value = normalizeLearningPath(res.path || [], res.topic || storeState.topic)
    closeStage()
    learningStore.setPath(path.value, res.topic || storeState.topic)
    const award = learningStore.awardPoints('path_regenerate', res.topic || storeState.topic, 15, { category: 'generate' })
    await learningStore.saveRemote(api)
    refreshTips()
    notice.value = award.awarded
      ? `已根据“${res.topic || storeState.topic}”生成 ${path.value.length} 个学习阶段，${award.message}`
      : `已根据“${res.topic || storeState.topic}”重新生成路径，本次不重复增加积分。`
  } catch (err) {
    error.value = err.message || '路径重新生成失败，请确认后端服务已启动。'
    path.value = normalizeLearningPath(fallbackPath(), storeState.topic)
    learningStore.setPath(path.value, storeState.topic)
    notice.value = '后端暂不可用，已切换到离线演示路径。'
  } finally {
    loading.value = false
  }
}

async function markStage() {
  if (!path.value.length) return
  const target = path.value.find(stage => !String(stage.status || '').includes('完成')) || path.value[0]
  const wasDone = String(target.status || '').includes('完成')
  target.status = '已完成'
  target.mastery = Math.max(Number(target.mastery || 0.68), 0.78)
  path.value = [...path.value]
  learningStore.setPath(path.value, storeState.topic)
  let award = { awarded: false, message: '阶段状态已记录，本次不重复增加积分。' }
  if (!wasDone) {
    award = learningStore.awardPoints('stage_complete', storeState.topic, 20, {
      oncePerDay: false,
      eventKey: `stage_complete:${storeState.topic}:${target.id || target.name}`,
      badge: '完成学习阶段'
    })
  }
  await learningStore.saveRemote(api)
  notice.value = award.awarded
    ? `已记录阶段完成：${target.name}，${award.message}`
    : `已记录阶段完成：${target.name}，本次不重复增加积分。`
}

onMounted(load)
</script>

<style scoped>
.clickable-stage {
  cursor: pointer;
  border: 1px solid rgba(79, 107, 237, 0.08);
  transition: transform 0.16s ease, border-color 0.16s ease, box-shadow 0.16s ease;
}

.clickable-stage:hover,
.clickable-stage:focus-visible,
.clickable-stage.active {
  transform: translateY(-2px);
  border-color: rgba(79, 107, 237, 0.28);
  box-shadow: 0 18px 42px rgba(79, 107, 237, 0.12);
  outline: none;
}

.stage-detail-link {
  margin-top: 10px;
  border: 0;
  background: transparent;
  color: #4f6bed;
  font-weight: 800;
  cursor: pointer;
  padding: 0;
}

.stage-detail-link:hover {
  color: #3154d4;
  text-decoration: underline;
}

.stage-detail-modal {
  width: min(1120px, 94vw);
}

.stage-detail-head {
  display: flex;
  justify-content: space-between;
  gap: 18px;
  align-items: flex-start;
  margin-bottom: 18px;
}

.stage-overview-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
  margin-bottom: 18px;
}

.stage-overview-card,
.knowledge-card,
.stage-task-strip {
  border: 1px solid rgba(148, 163, 184, 0.22);
  background: rgba(248, 250, 255, 0.86);
  border-radius: 18px;
  padding: 16px;
}

.stage-overview-card p {
  margin: 10px 0 0;
  color: #475569;
  line-height: 1.7;
}

.knowledge-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.knowledge-card h3 {
  margin: 0;
  color: #1f2937;
}

.knowledge-card p,
.knowledge-card li {
  color: #475569;
  line-height: 1.75;
}

.knowledge-card ul {
  margin: 8px 0 0;
  padding-left: 18px;
}

.soft-warning {
  margin: 12px 0;
  padding: 10px 12px;
  border-radius: 12px;
  background: rgba(244, 184, 96, 0.12);
  color: #8a5a13;
  line-height: 1.7;
}

.stage-task-strip {
  margin-top: 16px;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

@media (max-width: 900px) {
  .stage-detail-head,
  .stage-task-strip {
    grid-template-columns: 1fr;
    display: grid;
  }

  .stage-overview-grid,
  .knowledge-grid {
    grid-template-columns: 1fr;
  }
}
</style>

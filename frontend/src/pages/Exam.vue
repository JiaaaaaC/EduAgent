<template>
  <div class="grid two">
    <section class="panel">
      <div class="button-row" style="justify-content:space-between; align-items:flex-start">
        <div>
          <span class="kicker">Assessment Loop</span>
          <h2>在线测评诊断</h2>
          <p class="muted">
            当前主题：{{ storeState.topic }}。题目会根据最新学习主题生成，包含单选、判断、简答、计算和实验分析，提交后会更新学习报告与长效记忆计划。
          </p>
        </div>
        <button class="btn secondary" @click="load" :disabled="loadingQuestions">
          {{ loadingQuestions ? '正在生成题目...' : '重新生成题目' }}
        </button>
      </div>

      <div v-if="statusMessage" class="status-box"><span class="dot"></span>{{ statusMessage }}</div>
      <div v-if="error" class="alert">{{ error }}</div>

      <div class="grid">
        <div
          v-for="(q, index) in questions"
          :key="q.id"
          class="question"
          :class="{ correct: detailFor(q.id)?.correct, wrong: detailFor(q.id) && !detailFor(q.id)?.correct }"
        >
          <div class="button-row" style="justify-content:space-between; align-items:flex-start">
            <strong>Q{{ index + 1 }} · {{ q.topic }}</strong>
            <div class="button-row">
              <span class="badge purple">{{ typeLabel(q.type) }}</span>
              <span class="badge" :class="difficultyClass(q.difficulty)">{{ q.difficulty || '中等' }}</span>
              <span v-if="detailFor(q.id)" class="badge" :class="detailFor(q.id).correct ? 'green' : 'amber'">
                {{ detailFor(q.id).correct ? '正确' : '需复习' }}
              </span>
            </div>
          </div>

          <p>{{ q.question }}</p>

          <div v-if="q.options?.length" class="option-grid">
            <label
              v-for="option in q.options"
              :key="option"
              class="option-card"
              :class="{ selected: answers[q.id] === option }"
            >
              <input v-model="answers[q.id]" type="radio" :name="q.id" :value="option" />
              <span>{{ option }}</span>
            </label>
          </div>
          <textarea
            v-else
            v-model="answers[q.id]"
            placeholder="请输入解题过程、公式推导、设计思路或实验分析要点"
          ></textarea>

          <div v-if="detailFor(q.id)" class="status-box">
            <span class="dot"></span>
            <span>参考答案：{{ detailFor(q.id).answer }}；{{ detailFor(q.id).analysis }}</span>
          </div>
        </div>
      </div>

      <button class="btn" style="margin-top:14px" @click="submit" :disabled="submitting || !questions.length">
        {{ submitting ? '正在判分...' : '提交测评' }}
      </button>
    </section>

    <aside class="panel">
      <span class="kicker">Diagnosis Result</span>
      <h3>评分结果</h3>
      <div v-if="result">
        <div class="stage-index">{{ result.score_percent }}分</div>
        <p class="muted">正确 {{ result.correct_count }} / {{ result.total }} 题</p>
        <p class="risk">{{ result.adjustment }}</p>

        <h3>薄弱点</h3>
        <div class="button-row">
          <span v-for="w in result.weak_points" :key="w" class="tag">{{ w }}</span>
          <span v-if="!result.weak_points?.length" class="badge green">暂无明显薄弱点</span>
        </div>

        <h3 style="margin-top:18px">逐题反馈</h3>
        <div v-for="d in result.details" :key="d.id" class="knowledge-item">
          <strong>{{ d.correct ? '正确' : '需复习' }}：{{ d.question }}</strong>
          <p class="muted">{{ d.analysis }}</p>
        </div>
      </div>
      <p v-else class="muted">提交后显示得分、解析、薄弱点和路径调整建议。</p>
    </aside>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api/client'
import { useLearningStore } from '../stores/learningStore'

const learningStore = useLearningStore()
const storeState = learningStore.state
const questions = ref(storeState.examQuestions || [])
const answers = ref({})
const result = ref(Object.keys(storeState.examResult || {}).length ? storeState.examResult : null)
const submitting = ref(false)
const loadingQuestions = ref(false)
const error = ref('')
const statusMessage = ref('')

function fallbackQuestions(topic = storeState.topic || '傅里叶变换') {
  return [
    {
      id: 'mock-q1',
      type: 'choice',
      difficulty: '中等',
      topic: '核心概念',
      question: `${topic} 学习中，判断一个方法是否适用时最应该先关注什么？`,
      options: ['适用条件与变量含义', '答案是否足够短', '是否只需背诵结论', '是否完全不需要例题'],
      answer: '适用条件与变量含义',
      analysis: '不同主题的公式、算法或实验方法都有适用边界，先明确条件能减少机械套用。'
    },
    {
      id: 'mock-q2',
      type: 'judge',
      difficulty: '基础',
      topic: '概念边界',
      question: `学习 ${topic} 时，只要记住结论就能稳定解决迁移题。`,
      options: ['正确', '错误'],
      answer: '错误',
      analysis: '迁移题通常会改变条件或情境，需要理解原理、步骤和适用范围。'
    },
    {
      id: 'mock-q3',
      type: 'short',
      difficulty: '提高',
      topic: '迁移应用',
      question: `请用自己的话说明 ${topic} 的核心思想，并给出一个课程作业或实验中的应用场景。`,
      answer: '答案要点：说明核心概念、关键步骤、适用条件，并举出一个实验/作业/项目场景。',
      analysis: '简答题重点考查是否能把知识从记忆层面迁移到实际任务。'
    }
  ]
}

function fallbackResult(topic = storeState.topic || '当前主题') {
  const details = questions.value.map((q, index) => ({
    id: q.id,
    question: q.question,
    topic: q.topic || topic,
    correct: index === 0,
    answer: q.answer,
    analysis: q.analysis
  }))
  return {
    topic,
    score_percent: 72,
    correct_count: 1,
    total: questions.value.length || 3,
    weak_points: ['概念边界', '迁移应用'],
    adjustment: `建议围绕 ${topic} 增加 2 道专项练习，并复盘错题对应知识点。`,
    details
  }
}

function typeLabel(type) {
  return ({ choice: '单选题', judge: '判断题', short: '简答题', calculation: '计算题', experiment: '实验分析题' })[type] || type
}
function difficultyClass(difficulty) {
  return difficulty === '提高' ? 'amber' : difficulty === '基础' ? 'green' : 'purple'
}
function detailFor(id) {
  return result.value?.details?.find(item => item.id === id)
}
async function load() {
  if (loadingQuestions.value) return
  loadingQuestions.value = true
  error.value = ''
  statusMessage.value = '正在准备题目生成...'
  try {
    await learningStore.hydrateRemote(api)
    let res
    try {
      res = await api.examGenerateStream(storeState.topic, 'demo-student', {
        onStatus: (message) => { if (message) statusMessage.value = message },
        onPreview: (message) => { if (message) statusMessage.value = message },
        onProgress: (value, data) => {
          const message = data?.message || statusMessage.value || '正在生成题目...'
          statusMessage.value = `${message} ${Math.round(Number(value) || 0)}%`
        }
      })
    } catch (streamError) {
      res = await api.examGenerate(storeState.topic)
    }
    error.value = ''
    statusMessage.value = '题目生成完成。'
    questions.value = res.questions || []
    answers.value = {}
    result.value = null
    learningStore.setExamQuestions(questions.value, res.topic || storeState.topic)
    await learningStore.saveRemote(api)
  } catch (err) {
    statusMessage.value = ''
    error.value = err.message || '题目生成失败，请确认后端服务已启动。'
    questions.value = fallbackQuestions()
    answers.value = {}
    result.value = null
    learningStore.setExamQuestions(questions.value, storeState.topic)
  } finally {
    loadingQuestions.value = false
    if (!error.value) setTimeout(() => { statusMessage.value = '' }, 1200)
  }
}
async function submit() {
  if (submitting.value) return
  submitting.value = true
  error.value = ''
  try {
    result.value = await api.examSubmit(answers.value, storeState.topic)
    learningStore.setExamResult(result.value)
    await learningStore.saveRemote(api)
  } catch (err) {
    error.value = err.message || '提交测评失败，请稍后重试。'
    result.value = fallbackResult()
    learningStore.setExamResult(result.value)
  } finally {
    submitting.value = false
  }
}
onMounted(async () => {
  await learningStore.hydrateRemote(api)
  questions.value = storeState.examQuestions || []
  result.value = Object.keys(storeState.examResult || {}).length ? storeState.examResult : null
  if (!questions.value.length) await load()
})
</script>

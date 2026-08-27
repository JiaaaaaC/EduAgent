<template>
  <div class="grid">
    <section class="panel hero-soft">
      <div class="button-row" style="justify-content:space-between; align-items:flex-start">
        <div>
          <span class="kicker">Teacher Review Dashboard</span>
          <h2>教师看板</h2>
          <p class="muted">
            面向教学管理与资源审核的轻量预览模块。教师可查看低置信度资源、题库质量、
            班级薄弱点和常见问题，形成“学生学习—系统生成—教师复核—优质资源沉淀”的闭环。
          </p>
        </div>
        <span class="badge purple">Mock 教师端预览</span>
      </div>
    </section>

    <section class="stat-grid">
      <div v-for="item in overview" :key="item.label" class="stat-card">
        <span class="badge" :class="item.type">{{ item.state }}</span>
        <strong>{{ item.value }}</strong>
        <p class="muted">{{ item.label }}</p>
      </div>
    </section>

    <section class="grid two">
      <div class="panel">
        <span class="kicker">Review Queue</span>
        <h3>资源审核列表</h3>
        <div class="teacher-list">
          <article v-for="item in resources" :key="item.title" class="teacher-item">
            <div class="button-row" style="justify-content:space-between">
              <strong>{{ item.title }}</strong>
              <span class="badge" :class="item.status === '通过' ? 'green' : item.status === '建议补充' ? 'amber' : 'purple'">{{ item.status }}</span>
            </div>
            <p class="muted">主题：{{ item.topic }} · 可信度：{{ item.confidence }}%</p>
            <p>{{ item.suggestion }}</p>
          </article>
        </div>
      </div>

      <div class="panel">
        <span class="kicker">Question Bank</span>
        <h3>题库审核列表</h3>
        <div class="teacher-list">
          <article v-for="item in questions" :key="item.title" class="teacher-item">
            <div class="button-row" style="justify-content:space-between">
              <strong>{{ item.title }}</strong>
              <span class="badge" :class="item.type">{{ item.level }}</span>
            </div>
            <p class="muted">{{ item.desc }}</p>
            <p class="risk">{{ item.review }}</p>
          </article>
        </div>
      </div>
    </section>

    <section class="grid two">
      <div class="panel">
        <span class="kicker">Class Analytics</span>
        <h3>班级知识点掌握热力图</h3>
        <div class="heat-grid">
          <div v-for="item in heatmap" :key="item.name" class="heat-cell" :class="riskClass(item.mastery)">
            <strong>{{ item.name }}</strong>
            <span>{{ item.mastery }}%</span>
          </div>
        </div>
        <p class="muted">低掌握度知识点会进入教师复核队列，并触发系统推荐补充讲义、例题和专项练习。</p>
      </div>

      <div class="panel">
        <span class="kicker">Teaching Insights</span>
        <h3>常见问题排行</h3>
        <div class="teacher-list">
          <article v-for="(item, index) in faq" :key="item.question" class="teacher-item">
            <div class="button-row">
              <span class="stage-index mini">{{ index + 1 }}</span>
              <div>
                <strong>{{ item.question }}</strong>
                <p class="muted">出现 {{ item.count }} 次 · 建议沉淀为：{{ item.asset }}</p>
              </div>
            </div>
          </article>
        </div>
      </div>
    </section>

    <section class="grid two">
      <div class="panel">
        <span class="kicker">Resource Library</span>
        <h3>优秀资源沉淀</h3>
        <div class="solution-strip">
          <span v-for="item in assets" :key="item">{{ item }}</span>
        </div>
        <p class="muted">教师确认后的高质量资源可作为后续课程的可复用素材，提升优质资源利用效率。</p>
      </div>
      <div class="panel">
        <span class="kicker">Manual Review</span>
        <h3>需要人工复核的内容</h3>
        <div class="button-row">
          <span v-for="item in lowConfidence" :key="item" class="tag">{{ item }}</span>
        </div>
        <p class="risk">当系统发现公式缺失、题目过简单、来源不足或与画像不匹配时，会给出“建议补充”或“需人工复核”状态。</p>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useLearningStore } from '../stores/learningStore'

const learningStore = useLearningStore()
const storeState = learningStore.state
const topic = computed(() => storeState.topic || '傅里叶变换')

const overview = computed(() => [
  { label: '待审核资源', value: '6', state: '处理中', type: 'amber' },
  { label: '低置信度内容', value: '2', state: '需复核', type: 'purple' },
  { label: '班级平均掌握度', value: `${Math.round((storeState.report?.overall_mastery || 0.68) * 100)}%`, state: '动态', type: 'green' },
  { label: '已沉淀资源', value: '18', state: '可复用', type: 'green' }
])

const resources = computed(() => [
  { title: `${topic.value} 个性化讲义`, topic: topic.value, confidence: 92, status: '通过', suggestion: '结构完整，建议补充一页典型例题步骤图。' },
  { title: `${topic.value} 测评题库`, topic: topic.value, confidence: 86, status: '建议补充', suggestion: '部分选择题干扰项仍可增强，建议加入计算题或实验分析题。' },
  { title: `${topic.value} 微课脚本`, topic: topic.value, confidence: 78, status: '需复核', suggestion: '来源依据较少，建议教师确认公式与应用场景表述。' }
])

const questions = computed(() => [
  { title: '核心公式题', level: '中等', type: 'purple', desc: `围绕 ${topic.value} 的基本公式、变量含义和适用条件。`, review: '检查点：公式是否完整、解析是否说明推导思路。' },
  { title: '典型例题解析', level: '提高', type: 'amber', desc: '要求学生写出关键步骤，避免只选答案。', review: '检查点：是否有步骤分、是否覆盖常见错因。' },
  { title: '实验分析题', level: '提高', type: 'green', desc: '结合实验数据或代码输出解释现象。', review: '检查点：是否体现理论与实践结合。' }
])

const heatmap = computed(() => {
  const mastery = storeState.report?.knowledge_mastery || {}
  const fallback = {
    '基础概念': 76,
    '核心公式': 58,
    '典型例题': 64,
    '实验实践': 52,
    '错题复盘': 70,
    '应用迁移': 61
  }
  const source = Object.keys(mastery).length
    ? Object.fromEntries(Object.entries(mastery).map(([key, value]) => [key, Math.round(Number(value) * 100)]))
    : fallback
  return Object.entries(source).map(([name, value]) => ({ name, mastery: value }))
})

const faq = computed(() => [
  { question: `${topic.value} 的核心公式怎么理解？`, count: 18, asset: '公式讲解卡片' },
  { question: `怎样区分 ${topic.value} 中容易混淆的概念？`, count: 13, asset: '概念对比表' },
  { question: `${topic.value} 有哪些典型应用？`, count: 9, asset: '应用案例库' }
])

const assets = computed(() => [`${topic.value} PPT`, `${topic.value} 题库`, '错题解析模板', '实验报告模板', '微课脚本', '讲解稿'])
const lowConfidence = computed(() => ['来源依据不足', '公式推导缺失', '题目干扰项偏弱', '画像匹配度待确认'])

function riskClass(value) {
  if (value < 60) return 'heat-low'
  if (value < 75) return 'heat-mid'
  return 'heat-high'
}
</script>

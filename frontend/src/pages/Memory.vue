<template>
  <div class="memory-page">
    <section class="panel hero-soft">
      <div class="button-row" style="justify-content:space-between; align-items:flex-start">
        <div>
          <span class="kicker">Long-term Memory</span>
          <h2>{{ storeState.topic }} 长效记忆系统</h2>
          <p class="muted">
            根据测评错题、知识点掌握度和最近学习记录，生成间隔重复计划，帮助学生把一次性学习转化为长期保持。
          </p>
        </div>
        <button class="btn" @click="refreshMemory">刷新复习计划</button>
      </div>
      <div class="memory-stats">
        <div class="stat-card">
          <span class="badge green">成长积分</span>
          <strong>{{ growth.points || 0 }}</strong>
          <p class="muted">画像、资源、测评、辅导都会累积</p>
        </div>
        <div class="stat-card">
          <span class="badge">已解锁知识点</span>
          <strong>{{ unlockedCount }}</strong>
          <p class="muted">{{ unlockedPreview }}</p>
        </div>
        <div class="stat-card">
          <span class="badge amber">高风险复习</span>
          <strong>{{ highRiskCount }}</strong>
          <p class="muted">错题越多，复习间隔越短</p>
        </div>
      </div>
    </section>

    <div class="grid two">
      <section class="panel">
        <span class="kicker">Today Review</span>
        <h3>今日复习卡片</h3>
        <div v-for="item in plan" :key="item.id" class="memory-card" :class="riskClass(item.risk)">
          <div class="button-row" style="justify-content:space-between">
            <strong>{{ item.topic }}</strong>
            <span class="badge" :class="riskBadge(item.risk)">{{ item.risk }}</span>
          </div>
          <p class="muted">保持率估计：{{ Math.round((item.retention || 0) * 100) }}% · 错误次数：{{ item.wrong_count || 0 }}</p>
          <div class="progress-track"><span :style="{ width: `${Math.round((item.mastery || 0) * 100)}%` }"></span></div>
          <p>{{ item.task }}</p>
          <div class="button-row">
            <span class="tag">下次复习：{{ item.next_review }}</span>
            <span class="tag">{{ item.method }}</span>
          </div>
        </div>
      </section>

      <aside class="panel">
        <span class="kicker">Memory Methods</span>
        <h3>个性化记忆策略</h3>
        <div class="knowledge-item">
          <strong>间隔重复</strong>
          <p class="muted">掌握度越低、错题越多，复习间隔越短；掌握稳定后逐步拉长间隔。</p>
        </div>
        <div class="knowledge-item">
          <strong>错题归因</strong>
          <p class="muted">每次复习不只看答案，要标记错误来自概念、公式、步骤、实验还是迁移应用。</p>
        </div>
        <div class="knowledge-item">
          <strong>记忆宫殿提示</strong>
          <p class="muted">把抽象知识点放入熟悉场景，例如把公式、性质和例题分别对应到“入口、走廊、房间”。</p>
        </div>
        <h3 style="margin-top:18px">成长轨迹</h3>
        <div v-if="timeline.length" class="timeline compact-timeline">
          <div v-for="item in timeline" :key="`${item.time}-${item.event}`" class="timeline-item">
            <strong>{{ item.event }}</strong>
            <p class="muted">{{ item.time }} · +{{ item.points }} 分</p>
          </div>
        </div>
        <p v-else class="muted">完成画像、资源生成、辅导提问或在线测评后，这里会记录你的学习积累。</p>
      </aside>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { api } from '../api/client'
import { normalizeList, useLearningStore } from '../stores/learningStore'

const learningStore = useLearningStore()
const storeState = learningStore.state

const growth = computed(() => storeState.growth || { points: 0, badges: [], timeline: [], unlocked_knowledge: [] })
const plan = computed(() => {
  if (storeState.memoryPlan?.length) return storeState.memoryPlan
  const weak = normalizeList(storeState.weakPoints, [storeState.topic || '当前主题'])
  return weak.map((topic, index) => ({
    id: `memory-fallback-${index}`,
    topic,
    mastery: Math.max(0.35, 0.68 - index * 0.08),
    wrong_count: index + 1,
    retention: Math.max(0.32, 0.72 - index * 0.1),
    risk: index === 0 ? '中风险' : index > 2 ? '高风险' : '中风险',
    next_review: index === 0 ? '明天' : '2 天后',
    method: '间隔重复 + 例题迁移',
    task: `复习 ${topic}，完成 1 道解释题和 1 道应用题，并记录错因。`
  }))
})
const timeline = computed(() => (growth.value.timeline || []).slice().reverse())
const unlockedCount = computed(() => growth.value.unlocked_knowledge?.length || 0)
const unlockedPreview = computed(() => (growth.value.unlocked_knowledge || []).slice(0, 3).join('、') || '完成任务后自动解锁')
const highRiskCount = computed(() => plan.value.filter(item => item.risk === '高风险').length)

function riskClass(risk) {
  return risk === '高风险' ? 'risk-high' : risk === '中风险' ? 'risk-mid' : 'risk-low'
}
function riskBadge(risk) {
  return risk === '高风险' ? 'amber' : risk === '中风险' ? 'purple' : 'green'
}
async function refreshMemory() {
  learningStore.updateMemoryFromExam(storeState.examResult || {})
  learningStore.addAchievement(`刷新${storeState.topic}长效记忆计划`, 5)
  await learningStore.saveRemote(api)
}

onMounted(async () => {
  await learningStore.hydrateRemote(api)
  if (!storeState.memoryPlan?.length) learningStore.updateMemoryFromExam(storeState.examResult || {})
})
</script>

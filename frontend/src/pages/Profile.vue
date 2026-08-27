<template>
  <div class="grid profile-layout">
    <aside class="panel">
      <span class="kicker">Student Profile</span>
      <h3>学生基础信息</h3>
      <div class="info-list">
        <div><strong>专业</strong><br>{{ display(profile.major) }}</div>
        <div><strong>年级</strong><br>{{ display(profile.grade) }}</div>
        <div><strong>课程</strong><br>{{ display(profile.course) }}</div>
        <div><strong>目标</strong><br>{{ display(profile.goal) }}</div>
        <div><strong>基础</strong><br>{{ display(profile.foundation_level) }}</div>
        <div><strong>时间</strong><br>{{ display(profile.time_budget) }}</div>
      </div>
    </aside>

    <section class="panel">
      <span class="kicker">Conversational Profiling</span>
      <h2>对话式学习画像生成</h2>
      <p class="muted">输入学习需求后，系统会使用 Mock LLM 规则抽取画像，并生成能力雷达图与个性化推荐策略。</p>

      <label>
        学习需求
        <textarea v-model="text" :disabled="loading"></textarea>
      </label>

      <div class="button-row" style="margin-top:12px">
        <button class="btn" @click="extract" :disabled="loading">{{ loading ? '生成中...' : '一键生成画像' }}</button>
        <button class="btn secondary" @click="restoreExample" :disabled="loading">恢复示例画像</button>
      </div>

      <div class="step-list">
        <div v-for="(step, index) in steps" :key="step" class="step-item" :class="{ done: index <= activeStep && (loading || hasProfile) }">
          <span class="dot" :class="{ blue: index === activeStep && loading }"></span>
          {{ step }}
        </div>
      </div>
      <div v-if="statusMessage" class="status-box"><span class="dot"></span>{{ statusMessage }}</div>
      <div v-if="errorMessage" class="alert">{{ errorMessage }}</div>

      <EChart :option="radarOption" />
    </section>

    <aside class="panel">
      <span class="kicker">Personalized Strategy</span>
      <h3>画像结果与能力可视化</h3>
      <template v-if="hasProfile">
        <p class="muted"><strong>学习风格：</strong>{{ profile.learning_style }}</p>
        <p class="muted"><strong>推荐策略：</strong>{{ profile.recommended_strategy || `围绕${storeState.topic}补齐薄弱点，再通过例题、实验和测评巩固。` }}</p>
        <h3 style="margin-top:18px">薄弱点</h3>
        <div class="button-row"><span v-for="item in profile.weak_points" :key="item" class="tag">{{ item }}</span></div>
        <h3 style="margin-top:18px">资源偏好</h3>
        <div class="button-row"><span v-for="item in profile.resource_preference" :key="item" class="tag">{{ item }}</span></div>
        <h3 style="margin-top:18px">掌握度</h3>
        <div class="mastery-list">
          <div v-for="(value, key) in profile.mastery_score" :key="key">
            <div class="button-row" style="justify-content:space-between">
              <strong>{{ key }}</strong><span>{{ Math.round(Number(value) * 100) }}%</span>
            </div>
            <div class="progress"><span :style="{ width: `${Number(value) * 100}%` }"></span></div>
          </div>
        </div>
      </template>
      <p v-else class="muted">点击“一键生成画像”后，这里会展示学习风格、薄弱点、资源偏好和掌握度。</p>
    </aside>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '../api/client'
import EChart from '../components/EChart.vue'
import { useLearningStore } from '../stores/learningStore'

const defaultProfile = { weak_points: [], resource_preference: [], ability_scores: {}, mastery_score: {} }
const learningStore = useLearningStore()
const storeState = learningStore.state
const profile = computed(() => ({ ...defaultProfile, ...(storeState.profile || {}) }))
const loading = ref(false)
const errorMessage = ref('')
const statusMessage = ref('')
const activeStep = ref(-1)
const steps = ['正在解析学习需求', '正在提取专业与课程信息', '正在识别薄弱知识点', '正在生成学习偏好', '正在计算能力画像', '画像生成完成']
const text = ref(storeState.learningRequest)

const display = (value) => value || '待生成'
const normalizeProfile = (payload) => ({ ...defaultProfile, ...(payload?.profile || payload || {}) })
const hasProfile = computed(() => Boolean(profile.value.major && profile.value.course))
async function loadProfile() {
  errorMessage.value = ''
  try {
    await learningStore.hydrateRemote(api)
    text.value = storeState.learningRequest
  } catch {
    errorMessage.value = '后端服务未连接，请确认 http://127.0.0.1:8000 已启动。'
  }
}

async function restoreExample() {
  loading.value = true
  errorMessage.value = ''
  try {
    await learningStore.resetRemote(api)
    text.value = storeState.learningRequest
    statusMessage.value = '已恢复示例学习画像'
  } catch (error) {
    errorMessage.value = error.message || '恢复示例画像失败'
  } finally {
    loading.value = false
  }
}

async function extract() {
  if (loading.value) return
  loading.value = true
  errorMessage.value = ''
  statusMessage.value = ''
  try {
    let res
    try {
      res = await api.extractProfileStream(text.value, 'demo-student', {
        onStatus: (message) => { if (message) statusMessage.value = message },
        onPreview: (message) => { if (message) statusMessage.value = message },
        onProgress: (value) => {
          const progress = Math.max(0, Math.min(100, Number(value) || 0))
          activeStep.value = Math.min(steps.length - 1, Math.floor((progress / 100) * steps.length))
        }
      })
    } catch (streamError) {
      statusMessage.value = '流式画像生成暂不可用，正在完成兼容生成...'
      res = await api.extractProfile(text.value)
    }
    learningStore.setProfileResponse(res, text.value)
    await learningStore.saveRemote(api)
    activeStep.value = steps.length - 1
    statusMessage.value = `画像生成完成，当前主题：${storeState.topic}`
  } catch (error) {
    activeStep.value = -1
    errorMessage.value = error?.message?.includes('后端服务未连接')
      ? '后端服务未连接，请确认 http://127.0.0.1:8000 已启动。'
      : `画像生成失败：${error.message || '请稍后重试'}`
  } finally {
    loading.value = false
  }
}

const radarOption = computed(() => {
  const scores = profile.value.ability_scores || {}
  const fallback = { 数学基础: 55, 编程能力: 70, 理论理解: 60, 实践能力: 68, 学习主动性: 80, 当前掌握度: 45 }
  const data = Object.keys(scores).length ? scores : fallback
  const names = Object.keys(data)
  return {
    tooltip: {},
    radar: { indicator: names.map(name => ({ name, max: 100 })), radius: 105 },
    series: [{ type: 'radar', data: [{ value: names.map(name => Number(data[name])), name: '能力画像', areaStyle: { opacity: 0.22 } }] }]
  }
})

onMounted(loadProfile)

watch(text, (value) => {
  learningStore.setLearningRequest(value)
})
</script>

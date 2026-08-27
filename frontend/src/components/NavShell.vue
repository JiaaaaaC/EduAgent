<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">EA</div>
        <div>
          <strong>EduAgent</strong>
          <span>AI 学习多智能体平台</span>
        </div>
      </div>
      <nav>
        <RouterLink v-for="item in nav" :key="item.path" :to="item.path">
          <component :is="item.icon" size="18" />
          {{ item.label }}
        </RouterLink>
      </nav>
      <div class="side-note">
        <strong>演示闭环</strong><br />
        当前主题：{{ storeState.topic || '默认演示主题' }}<br />
        画像构建 → {{ storeState.topic || '主题' }}资源生成 → 路径规划 → 测评反馈
      </div>
    </aside>

    <main class="main">
      <header class="topbar">
        <div>
          <span class="eyebrow">EduAgent 智能学习平台</span>
          <h1>{{ routeTitle }}</h1>
        </div>
        <div class="status-strip">
          <div class="status-pill"><span class="dot" :class="backendOnline ? 'green' : 'amber'"></span>后端：{{ backendOnline ? '已连接' : '未连接' }}</div>
          <button class="status-pill settings-trigger" @click="openSettings">
            <Settings size="16" />
            模型：{{ llmStatus }}
          </button>
          <div class="status-pill"><span class="dot blue"></span>RAG 知识库已加载</div>
        </div>
      </header>

      <RouterView v-slot="{ Component, route: viewRoute }">
        <PageErrorBoundary>
          <Transition name="route-fade">
            <KeepAlive :max="12">
              <component :is="Component" :key="viewRoute.name || viewRoute.path" />
            </KeepAlive>
          </Transition>
        </PageErrorBoundary>
      </RouterView>
    </main>

    <div v-if="showSettings" class="modal-mask" @click.self="showSettings = false">
      <div class="modal settings-modal">
        <div class="button-row" style="justify-content:space-between">
          <div>
            <span class="kicker">Model Settings</span>
            <h2>模型设置 / API 配置</h2>
            <p class="muted">平台默认支持离线演示，并可按需接入讯飞星火、DeepSeek 和通义千问等模型服务。密钥仅用于本机运行配置，页面不会展示完整内容。</p>
          </div>
        </div>

        <label>
          Provider
          <select v-model="form.provider" @change="applyProviderDefaults">
            <option value="mock">Mock 离线演示</option>
            <option value="spark">讯飞星火 Spark</option>
            <option value="deepseek">DeepSeek</option>
            <option value="qwen">通义千问 Qwen</option>
          </select>
        </label>

        <div v-if="form.provider === 'spark'" class="settings-grid">
          <label>APPID <input v-model="form.appid" type="password" :placeholder="secretHint('appid')" /></label>
          <label>API Key <input v-model="form.api_key" type="password" :placeholder="secretHint('api_key')" /></label>
          <label>API Secret <input v-model="form.api_secret" type="password" :placeholder="secretHint('api_secret')" /></label>
          <label>Spark API URL <input v-model="form.base_url" /></label>
          <label>Domain <input v-model="form.domain" /></label>
          <label>Model Label <input v-model="form.model" /></label>
        </div>

        <div v-else-if="form.provider !== 'mock'" class="settings-grid">
          <label>API Key <input v-model="form.api_key" type="password" :placeholder="secretHint('api_key')" /></label>
          <label>Base URL <input v-model="form.base_url" /></label>
          <label>Model <input v-model="form.model" /></label>
        </div>

        <div v-else class="status-box">
          <span class="dot"></span>
          当前使用 Mock LLM，可离线完整演示所有核心流程。
        </div>

        <div v-if="settingsMessage" class="status-box"><span class="dot"></span>{{ settingsMessage }}</div>
        <div v-if="settingsError" class="alert">{{ settingsError }}</div>

        <div class="modal-actions">
          <span class="muted">配置失败时系统会自动回到 Mock 演示模式。</span>
          <div class="button-row">
            <button class="btn secondary" @click="restoreMock" :disabled="saving">恢复 Mock</button>
          <button class="btn ghost" @click="testSettings" :disabled="testing">
            {{ testing ? '测试连接中...' : '测试连接' }}
          </button>
          <button class="btn" @click="saveSettings" :disabled="saving">
            {{ saving ? '保存中...' : '保存配置' }}
          </button>
            <button class="btn secondary" @click="showSettings = false">关闭</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import {
  Bot,
  Brain,
  ChartNoAxesCombined,
  ClipboardCheck,
  Database,
  FileText,
  GraduationCap,
  Home,
  MessageSquare,
  Route,
  Settings,
  Sparkles,
  UsersRound
} from 'lucide-vue-next'
import { api } from '../api/client'
import PageErrorBoundary from './PageErrorBoundary.vue'
import { useLearningStore } from '../stores/learningStore'

const learningStore = useLearningStore()
const storeState = learningStore.state

const nav = [
  { path: '/', label: '学习工作台', icon: Home },
  { path: '/profile', label: '学习画像', icon: GraduationCap },
  { path: '/resources', label: '资源生成', icon: Bot },
  { path: '/knowledge-graph', label: '知识图谱', icon: ChartNoAxesCombined },
  { path: '/path', label: '学习路径', icon: Route },
  { path: '/tutor', label: '智能辅导', icon: MessageSquare },
  { path: '/exam', label: '在线测评', icon: ClipboardCheck },
  { path: '/report', label: '学习报告', icon: ChartNoAxesCombined },
  { path: '/memory', label: '长效记忆', icon: Brain },
  { path: '/teacher', label: '教师看板', icon: UsersRound },
  { path: '/knowledge', label: '知识库管理', icon: Database },
  { path: '/iflytek', label: '讯飞能力', icon: Sparkles },
  { path: '/system', label: '系统说明', icon: FileText }
]

const route = useRoute()
const routeTitle = computed(() => nav.find(item => item.path === route.path)?.label || 'EduAgent')

const showSettings = ref(false)
const llmStatus = ref('Mock LLM 离线演示')
const savedConfig = ref({})
const settingsMessage = ref('')
const settingsError = ref('')
const saving = ref(false)
const testing = ref(false)
const backendOnline = ref(false)

const form = reactive({
  provider: 'mock',
  appid: '',
  api_key: '',
  api_secret: '',
  base_url: '',
  domain: '',
  model: ''
})

function secretHint(field) {
  const labels = { appid: '已保存 APPID，留空则保持不变', api_key: '已保存 API Key，留空则保持不变', api_secret: '已保存 API Secret，留空则保持不变' }
  const flags = { appid: 'has_appid', api_key: 'has_api_key', api_secret: 'has_api_secret' }
  return savedConfig.value?.[flags[field]] ? labels[field] : '未配置'
}

function applyProviderDefaults() {
  settingsMessage.value = ''
  settingsError.value = ''
  if (form.provider === 'spark') {
    form.base_url ||= 'wss://spark-api.xf-yun.com/v4.0/chat'
    form.domain ||= '4.0Ultra'
    form.model ||= 'spark-ultra'
  }
  if (form.provider === 'deepseek') {
    form.base_url ||= 'https://api.deepseek.com/v1'
    form.model ||= 'deepseek-chat'
  }
  if (form.provider === 'qwen') {
    form.base_url ||= 'https://dashscope.aliyuncs.com/compatible-mode/v1'
    form.model ||= 'qwen-plus'
  }
}

function fillForm(config = {}) {
  savedConfig.value = config
  form.provider = config.provider || 'mock'
  form.appid = ''
  form.api_key = ''
  form.api_secret = ''
  form.base_url = config.base_url || ''
  form.domain = config.domain || ''
  form.model = config.model || ''
  applyProviderDefaults()
}

async function loadSettings() {
  try {
    const res = await api.getLlmSettings()
    fillForm(res.config)
    llmStatus.value = res.status || 'Mock LLM 离线演示'
  } catch {
    llmStatus.value = 'API 未配置'
  }
}

async function loadBackendStatus() {
  try {
    const data = await api.health()
    backendOnline.value = api.isBackendHealthy(data)
  } catch {
    backendOnline.value = false
  }
}

function openSettings() {
  showSettings.value = true
  settingsMessage.value = ''
  settingsError.value = ''
  loadSettings()
}

function payloadFromForm() {
  const payload = {
    provider: form.provider,
    base_url: form.base_url,
    domain: form.domain,
    model: form.model
  }
  if (form.appid) payload.appid = form.appid
  if (form.api_key) payload.api_key = form.api_key
  if (form.api_secret) payload.api_secret = form.api_secret
  return payload
}

async function testSettings() {
  testing.value = true
  settingsMessage.value = ''
  settingsError.value = ''
  try {
    const res = await api.testLlmSettings(payloadFromForm())
    if (res.success) settingsMessage.value = res.message
    else settingsError.value = res.message || '连接失败，已降级 Mock'
  } catch (error) {
    settingsError.value = error.message || '连接失败，已降级 Mock'
  } finally {
    testing.value = false
  }
}

async function saveSettings() {
  saving.value = true
  settingsMessage.value = ''
  settingsError.value = ''
  try {
    const res = await api.saveLlmSettings(payloadFromForm())
    fillForm(res.config)
    llmStatus.value = res.status || 'Mock LLM 离线演示'
    settingsMessage.value = res.message || '模型配置已保存'
  } catch (error) {
    settingsError.value = error.message || '保存失败'
  } finally {
    saving.value = false
  }
}

async function restoreMock() {
  form.provider = 'mock'
  form.appid = ''
  form.api_key = ''
  form.api_secret = ''
  form.base_url = ''
  form.domain = ''
  form.model = ''
  await saveSettings()
}

onMounted(async () => {
  learningStore.hydrateLocal()
  await loadBackendStatus()
  await loadSettings()
})
</script>

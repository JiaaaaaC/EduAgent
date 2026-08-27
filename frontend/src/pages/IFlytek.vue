<template>
  <div class="grid">
    <section class="hero" style="min-height:320px">
      <div>
        <span class="badge green">Xunfei AI Capabilities</span>
        <h2>讯飞能力接入</h2>
        <p>系统支持接入讯飞星火大模型及讯飞开放平台的语音、OCR、向量化等能力，用于扩展学习需求理解、课程资源生成、语音交互与学习报告讲解等场景。</p>
        <div class="button-row">
          <RouterLink class="btn" to="/tutor">体验语音提问</RouterLink>
          <RouterLink class="btn ghost" to="/knowledge">上传资料与 OCR</RouterLink>
        </div>
      </div>
      <div class="hero-visual">
        <div class="panel">
          <span class="kicker">当前配置</span>
          <h3>{{ config.has_appid && config.has_api_key ? '已保存讯飞凭据' : 'Mock 演示模式' }}</h3>
          <p class="muted">APPID：{{ config.appid || '未配置' }}<br />API Key：{{ config.api_key || '未配置' }}<br />API Secret：{{ config.api_secret || '未配置' }}</p>
        </div>
      </div>
    </section>

    <section class="grid two">
      <div class="panel">
        <span class="kicker">Service Config</span>
        <h2>讯飞开放平台能力配置</h2>
        <p class="muted">这里仅保存本机运行时配置，接口返回均为脱敏信息。未配置真实密钥时，所有能力使用 Mock 结果完成演示。</p>
        <div class="settings-grid">
          <label>APPID <input v-model="form.appid" type="password" :placeholder="config.has_appid ? '已保存，留空保持不变' : '未配置'" /></label>
          <label>API Key <input v-model="form.api_key" type="password" :placeholder="config.has_api_key ? '已保存，留空保持不变' : '未配置'" /></label>
          <label>API Secret <input v-model="form.api_secret" type="password" :placeholder="config.has_api_secret ? '已保存，留空保持不变' : '未配置'" /></label>
        </div>
        <h3 style="margin-top:16px">启用服务</h3>
        <div class="grid two">
          <label v-for="item in serviceOptions" :key="item.key" class="service-switch">
            <span>{{ item.label }}</span>
            <input v-model="form.enabled_services[item.key]" type="checkbox" />
          </label>
        </div>
        <div v-if="notice" class="status-box"><span class="dot"></span>{{ notice }}</div>
        <div v-if="error" class="alert">{{ error }}</div>
        <div class="button-row" style="margin-top:14px">
          <button class="btn" @click="save" :disabled="saving">{{ saving ? '保存中...' : '保存讯飞配置' }}</button>
          <button class="btn ghost" @click="test('spark')" :disabled="testing">测试星火</button>
        </div>
      </div>

      <aside class="panel">
        <span class="kicker">Security</span>
        <h3>安全说明</h3>
        <p class="muted">APPID、API Key、API Secret 不会在页面完整展示，也不会写死在源码中。运行时配置文件已加入忽略列表，避免提交到公开仓库。</p>
        <p class="risk">真实接口失败时，系统自动降级到 Mock 演示模式，不影响画像、资源、辅导、测评和报告流程。</p>
      </aside>
    </section>

    <section class="xflytek-grid">
      <article v-for="cap in capabilities" :key="cap.key" class="panel capability-card">
        <div class="button-row" style="justify-content:space-between">
          <div class="capability-icon"><Sparkles size="20" /></div>
          <span class="badge" :class="badgeClass(cap.status)">{{ cap.status }}</span>
        </div>
        <h3>{{ cap.name }}</h3>
        <p class="muted">{{ cap.usage }}</p>
        <div class="button-row">
          <button class="btn ghost" @click="test(cap.key)" :disabled="testing">测试按钮</button>
          <RouterLink class="btn secondary" to="/about">文档说明</RouterLink>
        </div>
      </article>
    </section>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { Sparkles } from 'lucide-vue-next'
import { api } from '../api/client'

const config = ref({})
const capabilities = ref([])
const notice = ref('')
const error = ref('')
const saving = ref(false)
const testing = ref(false)

const form = reactive({
  appid: '',
  api_key: '',
  api_secret: '',
  enabled_services: {
    spark: true,
    asr: false,
    tts: false,
    ocr: false,
    embedding: false,
    ppt: false
  }
})

const serviceOptions = [
  { key: 'spark', label: '讯飞星火大模型' },
  { key: 'asr', label: '语音识别' },
  { key: 'tts', label: '语音合成' },
  { key: 'ocr', label: 'OCR 识别' },
  { key: 'embedding', label: '文本向量化' },
  { key: 'ppt', label: '智能 PPT' }
]

function badgeClass(status) {
  if (status.includes('已接入')) return 'green'
  if (status.includes('Mock')) return 'amber'
  return 'purple'
}

function fill(data) {
  config.value = data.config || {}
  capabilities.value = data.capabilities || []
  form.appid = ''
  form.api_key = ''
  form.api_secret = ''
  form.enabled_services = { ...form.enabled_services, ...(config.value.enabled_services || {}) }
}

function payload() {
  const body = { enabled_services: form.enabled_services }
  if (form.appid) body.appid = form.appid
  if (form.api_key) body.api_key = form.api_key
  if (form.api_secret) body.api_secret = form.api_secret
  return body
}

async function load() {
  try {
    fill(await api.getIflytekSettings())
  } catch (err) {
    error.value = err.message || '讯飞配置加载失败'
  }
}

async function save() {
  saving.value = true
  notice.value = ''
  error.value = ''
  try {
    const res = await api.saveIflytekSettings(payload())
    config.value = res.config
    notice.value = res.message || '讯飞配置已保存'
  } catch (err) {
    error.value = err.message || '保存失败'
  } finally {
    saving.value = false
  }
}

async function test(service) {
  testing.value = true
  notice.value = ''
  error.value = ''
  try {
    const res = await api.testIflytekService(service, payload())
    if (res.result?.success) notice.value = res.result.message
    else error.value = res.result?.message || '测试失败'
    config.value = res.config || config.value
  } catch (err) {
    error.value = err.message || '测试失败'
  } finally {
    testing.value = false
  }
}

onMounted(load)
</script>

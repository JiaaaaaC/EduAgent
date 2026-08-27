export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  'http://127.0.0.1:8000'
).replace(/\/$/, '')

export const API_ORIGIN = API_BASE_URL
export const API_BASE = `${API_BASE_URL}/api`

function apiOrigins() {
  const origins = [API_BASE_URL]
  if (API_BASE_URL === 'http://127.0.0.1:8000') origins.push('http://localhost:8000')
  if (API_BASE_URL === 'http://localhost:8000') origins.push('http://127.0.0.1:8000')
  return Array.from(new Set(origins))
}

function exportOrigins() {
  // Same-origin /api is served by Vite proxy in dev and avoids browser CORS/PNA
  // failures on file downloads. Direct origins are kept as fallbacks.
  return Array.from(new Set(['', ...apiOrigins()]))
}

export const apiDiagnostics = {
  lastError: '',
  lastErrorAt: '',
  lastPath: '',
  backendReachable: 'unknown',
  lastHealth: null
}

export function isBackendHealthy(data) {
  return Boolean(data?.status === 'ok' || data?.app === 'EduAgent' || data?.backend === true)
}

function healthUrls() {
  return Array.from(new Set(['/api/health', ...apiOrigins().map(origin => `${origin}/api/health`)]))
}

function updateDiagnostics(status, path = '', error = '') {
  apiDiagnostics.backendReachable = status
  apiDiagnostics.lastPath = path
  if (error) {
    apiDiagnostics.lastError = error
    apiDiagnostics.lastErrorAt = new Date().toLocaleString()
  }
}

async function fetchJson(url, options) {
  const res = await fetch(url, options)
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

export async function checkBackendHealth() {
  const candidates = healthUrls()
  for (const url of candidates) {
    try {
      const data = await fetchJson(url)
      console.log('[Health] result', data)
      apiDiagnostics.lastHealth = data
      if (isBackendHealthy(data)) {
        updateDiagnostics('online', '/health')
        return true
      }
    } catch (error) {
      updateDiagnostics('offline', '/health', error.message || 'health check failed')
    }
  }
  return false
}

async function healthData() {
  const candidates = healthUrls()
  let lastError = null
  for (const url of candidates) {
    try {
      const data = await fetchJson(url)
      apiDiagnostics.lastHealth = data
      if (isBackendHealthy(data)) {
        updateDiagnostics('online', '/health')
        return data
      }
      lastError = new Error('health response is not recognized')
    } catch (error) {
      lastError = error
    }
  }
  updateDiagnostics('offline', '/health', lastError?.message || 'health check failed')
  throw new Error('后端服务未连接，请确认 http://127.0.0.1:8000 已启动')
}

function normalizeBody(body) {
  if (!body || typeof body === 'string' || body instanceof FormData) return body
  return JSON.stringify(body)
}

async function readErrorMessage(res) {
  let message = `HTTP ${res.status}`
  try {
    const data = await res.clone().json()
    message = data.detail || data.message || message
  } catch {
    const text = await res.text()
    message = text || message
  }
  return message
}

async function request(path, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) }
  const body = normalizeBody(options.body)
  if (body instanceof FormData) delete headers['Content-Type']
  const config = { ...options, headers, body }
  const urls = Array.from(new Set([`${API_BASE}${path}`, `/api${path}`, ...apiOrigins().map(origin => `${origin}/api${path}`)]))
  let lastNetworkError = null
  let lastHttpError = null
  for (const url of urls) {
    let res
    try {
      res = await fetch(url, config)
    } catch (error) {
      lastNetworkError = error
      console.warn('[API] request failed, trying fallback if available', url, error)
      continue
    }
    if (!res.ok) {
      const message = await readErrorMessage(res)
      lastHttpError = new Error(message)
      console.warn('[API] request returned error, trying fallback if available', url, message)
      continue
    }
    updateDiagnostics('online', path)
    const contentType = res.headers.get('content-type') || ''
    if (contentType.includes('application/json')) return res.json()
    return res.blob()
  }
  const healthy = await checkBackendHealth()
  const message = healthy
    ? `后端已连接，但请求 ${path} 失败：${lastHttpError?.message || lastNetworkError?.message || '网络请求异常'}`
    : '后端服务未连接，请确认 http://127.0.0.1:8000 已启动'
  updateDiagnostics(healthy ? 'error' : 'offline', path, message)
  throw new Error(message)
}

async function streamRequest(path, body, handlers = {}) {
  const payload = JSON.stringify(body || {})
  const urls = Array.from(new Set([`/api${path}`, `${API_BASE}${path}`, ...apiOrigins().map(origin => `${origin}/api${path}`)]))
  let lastError = null
  for (const url of urls) {
    try {
      const res = await fetch(url, {
        method: 'POST',
        cache: 'no-store',
        headers: { 'Content-Type': 'application/json' },
        body: payload
      })
      if (!res.ok) {
        lastError = new Error(await readErrorMessage(res))
        continue
      }
      if (!res.body) return res.json()
      const reader = res.body.getReader()
      const decoder = new TextDecoder('utf-8')
      let buffer = ''
      let finalData = null
      let streamError = ''
      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const parts = buffer.split('\n\n')
        buffer = parts.pop() || ''
        for (const part of parts) {
          const eventLine = part.split('\n').find(line => line.startsWith('event:'))
          const dataLine = part.split('\n').find(line => line.startsWith('data:'))
          const eventName = eventLine ? eventLine.replace(/^event:\s*/, '').trim() : 'message'
          const rawData = dataLine ? dataLine.replace(/^data:\s*/, '') : '{}'
          let data
          try {
            data = JSON.parse(rawData)
          } catch {
            data = { text: rawData }
          }
          if (eventName === 'status') handlers.onStatus?.(data.message || data.text || '')
          if (eventName === 'chunk') handlers.onChunk?.(data.text || '')
          if (eventName === 'preview') handlers.onPreview?.(data.text || data.message || '', data)
          if (eventName === 'agent') handlers.onAgent?.(data)
          if (eventName === 'progress') handlers.onProgress?.(data.progress ?? data.value ?? data.percent ?? 0, data)
          if (eventName === 'warning') handlers.onWarning?.(data.message || data.text || '')
          if (eventName === 'error') {
            streamError = data.message || data.text || '流式生成失败'
            handlers.onError?.(streamError)
          }
          if (eventName === 'done') finalData = data
        }
      }
      if (streamError && !finalData) throw new Error(streamError)
      if (!finalData) throw new Error(`流式接口未返回完成事件：${path}`)
      updateDiagnostics('online', path)
      return finalData
    } catch (error) {
      lastError = error
    }
  }
  throw lastError || new Error(`流式请求失败：${path}`)
}

function filenameFromDisposition(disposition, fallback) {
  if (!disposition) return fallback
  const utf8Match = disposition.match(/filename\*=UTF-8''([^;]+)/i)
  if (utf8Match) return decodeURIComponent(utf8Match[1])
  const plainMatch = disposition.match(/filename="?([^";]+)"?/i)
  return plainMatch ? plainMatch[1] : fallback
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename || 'eduagent-export'
  document.body.appendChild(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1200)
}

async function exportRequest(path, title, content, fallbackExtension) {
  const body = JSON.stringify({ title, content })
  console.log('[Export] API_BASE_URL', API_BASE_URL)
  console.log('[Export] export type', path)
  const health = await checkBackendHealth()
  console.log('[Export] health result', health)
  if (!health) {
    const message = '后端服务未连接，请确认 http://127.0.0.1:8000 已启动。'
    updateDiagnostics('offline', path, message)
    throw new Error(message)
  }

  let lastNetworkError = null
  let lastHttpError = null
  for (const origin of exportOrigins()) {
    const url = `${origin}/api${path}`
    console.log('[Export] request url', url)
    let res
    try {
      res = await fetch(url, {
        method: 'POST',
        cache: 'no-store',
        headers: { 'Content-Type': 'application/json' },
        body
      })
    } catch (error) {
      lastNetworkError = error
      console.warn('[Export] request failed, will try next origin if available', url, error)
      continue
    }

    const contentType = res.headers.get('content-type') || ''
    console.log('[Export] response status', res.status)
    console.log('[Export] response content-type', contentType)

    if (!res.ok) {
      const detail = await readErrorMessage(res)
      lastHttpError = { status: res.status, detail, url }
      console.warn('[Export] response error, will try next origin if available', url, res.status, detail)
      continue
    }

    updateDiagnostics('online', path)
    if (contentType.includes('application/json')) {
      const data = await res.json()
      data.download_origin = origin
      return data
    }
    const blob = await res.blob()
    return {
      blob,
      download_origin: origin,
      filename: filenameFromDisposition(res.headers.get('content-disposition'), `${title || 'eduagent-export'}${fallbackExtension}`)
    }
  }

  let message
  if (lastHttpError?.status === 404) {
    message = `后端已连接，但导出接口路径不存在：${lastHttpError.url}`
  } else if (lastHttpError?.status >= 500) {
    message = `后端已连接，但导出接口执行失败：${lastHttpError.detail || '请查看后端窗口日志。'}`
  } else if (lastHttpError) {
    message = `后端已连接，但导出接口返回 ${lastHttpError.status}：${lastHttpError.detail || '请求失败'}`
  } else {
    message = `后端已连接，但导出请求失败：${lastNetworkError?.message || 'Failed to fetch'}。请检查浏览器 Network 中 OPTIONS/POST 是否被 CORS、代理或安全策略拦截。`
  }
  updateDiagnostics('error', path, message)
  throw new Error(message)
}
function absoluteDownloadUrl(downloadUrlOrFilename, origin = API_BASE_URL) {
  if (!downloadUrlOrFilename) return ''
  if (/^https?:\/\//i.test(downloadUrlOrFilename)) return downloadUrlOrFilename
  if (downloadUrlOrFilename.startsWith('/')) return `${origin}${downloadUrlOrFilename}`
  return `${origin}/api/export/download/${encodeURIComponent(downloadUrlOrFilename)}`
}

async function downloadExportResult(result, fallbackFilename = 'eduagent-export') {
  if (!result) throw new Error('导出接口未返回文件信息。')
  if (result instanceof Blob) {
    downloadBlob(result, fallbackFilename)
    return { filename: fallbackFilename, message: '文件已生成并开始下载。' }
  }
  if (result.blob) {
    downloadBlob(result.blob, result.filename || fallbackFilename)
    return { filename: result.filename || fallbackFilename, message: '文件已生成并开始下载。' }
  }
  const downloadOrigin = Object.prototype.hasOwnProperty.call(result, 'download_origin')
    ? result.download_origin
    : API_BASE_URL
  const url = absoluteDownloadUrl(result.download_url || result.filename, downloadOrigin)
  if (!url) throw new Error('文件生成成功，但下载失败，请检查 download 接口。')
  let res
  try {
    res = await fetch(url)
  } catch (error) {
    throw new Error(`文件生成成功，但下载失败，请检查 download 接口。${error.message || ''}`)
  }
  if (!res.ok) {
    throw new Error('文件生成成功，但下载失败，请检查 download 接口。')
  }
  const blob = await res.blob()
  const filename = result.filename || filenameFromDisposition(res.headers.get('content-disposition'), fallbackFilename)
  downloadBlob(blob, filename)
  return { filename, message: result.message || '文件已生成并开始下载。' }
}

function downloadUrl(filename) {
  return absoluteDownloadUrl(filename, '')
}

export const api = {
  health: healthData,
  checkBackendHealth,
  isBackendHealthy,
  getProfile: (userId = 'demo-student') => request(`/profile/${userId}`),
  extractProfile: (text, userId = 'demo-student') => request('/profile/extract', { method: 'POST', body: { user_id: userId, text } }),
  extractProfileStream: (text, userId = 'demo-student', handlers = {}) => streamRequest('/profile/extract/stream', { user_id: userId, text }, handlers),
  generateResources: (topic, userId = 'demo-student') => request('/resources/generate', { method: 'POST', body: { user_id: userId, topic } }),
  generateResourcesStream: (topic, userId = 'demo-student', handlers = {}) => streamRequest('/resources/generate/stream', { user_id: userId, topic }, handlers),
  listResources: (userId = 'demo-student') => request(`/resources/list?user_id=${userId}`),
  generatePath: (payloadOrGoal, userId = 'demo-student', topic = '') => {
    const body = typeof payloadOrGoal === 'object'
      ? { user_id: userId, ...payloadOrGoal }
      : { user_id: userId, goal: payloadOrGoal, topic }
    return request('/path/generate', { method: 'POST', body })
  },
  generatePathStream: (payload, handlers = {}) => streamRequest('/path/generate/stream', { user_id: 'demo-student', ...payload }, handlers),
  getPath: (userId = 'demo-student') => request(`/path/${userId}`),
  updatePath: (payload) => request('/path/update', { method: 'POST', body: payload }),
  tutorChat: (payload) => request('/tutor/chat', { method: 'POST', body: payload }),
  tutorChatStream: (payload, handlers) => streamRequest('/tutor/chat/stream', payload, handlers),
  examGenerate: (topic, userId = 'demo-student') => request('/exam/generate', { method: 'POST', body: { user_id: userId, topic } }),
  examGenerateStream: (topic, userId = 'demo-student', handlers = {}) => streamRequest('/exam/generate/stream', { user_id: userId, topic }, handlers),
  examSubmit: (answers, topic = '', userId = 'demo-student') => request('/exam/submit', { method: 'POST', body: { user_id: userId, topic, answers } }),
  getReport: (userId = 'demo-student') => request(`/report/${userId}`),
  generateReportStream: (userId = 'demo-student', handlers = {}) => streamRequest(`/report/generate/stream?user_id=${encodeURIComponent(userId)}`, {}, handlers),
  knowledgeStats: () => request('/knowledge/stats'),
  knowledgeFolders: () => request('/knowledge/folders'),
  createKnowledgeFolder: (payload) => request('/knowledge/folders', { method: 'POST', body: payload }),
  updateKnowledgeFolder: (folderId, payload) => request(`/knowledge/folders/${folderId}`, { method: 'PATCH', body: payload }),
  deleteKnowledgeFolder: (folderId) => request(`/knowledge/folders/${folderId}`, { method: 'DELETE' }),
  knowledgeList: (filters = {}) => {
    const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value !== '' && value != null)).toString()
    return request(`/knowledge/list${query ? `?${query}` : ''}`)
  },
  knowledgeSearch: (queryOrPayload) => {
    const body = typeof queryOrPayload === 'object'
      ? { top_k: 10, mode: 'hybrid', ...queryOrPayload }
      : { query: queryOrPayload, top_k: 10, mode: 'hybrid' }
    return request('/knowledge/search', { method: 'POST', body })
  },
  knowledgeDocument: (documentId) => request(`/knowledge/documents/${documentId}`),
  updateKnowledgeDocument: (documentId, payload) => request(`/knowledge/documents/${documentId}`, { method: 'PATCH', body: payload }),
  knowledgeVersions: (documentId) => request(`/knowledge/documents/${documentId}/versions`),
  uploadKnowledgeVersion: (documentId, file) => {
    const form = new FormData()
    form.append('file', file)
    return request(`/knowledge/documents/${documentId}/versions`, { method: 'POST', body: form })
  },
  rollbackKnowledgeVersion: (documentId, versionNumber) => request(`/knowledge/documents/${documentId}/rollback`, { method: 'POST', body: { version_number: versionNumber } }),
  reindexKnowledgeDocument: (documentId) => request(`/knowledge/documents/${documentId}/reindex`, { method: 'POST', body: {} }),
  knowledgeSource: (documentId, chunkId = '') => request(`/knowledge/documents/${documentId}/source${chunkId ? `?chunk_id=${encodeURIComponent(chunkId)}` : ''}`),
  exportKnowledgeChunks: (chunks, format = 'markdown', title = '知识库精选资料') => request('/knowledge/chunks/export', { method: 'POST', body: { chunks, format, title } }),
  deleteKnowledge: (documentId) => request(`/knowledge/${documentId}`, { method: 'DELETE' }),
  uploadKnowledge: (file, topic = '机器学习', source = '', metadata = {}) => {
    const form = new FormData()
    form.append('file', file)
    form.append('topic', topic)
    if (source) form.append('source', source)
    Object.entries(metadata).forEach(([key, value]) => {
      if (value !== undefined && value !== null) form.append(key, Array.isArray(value) ? value.join('、') : value)
    })
    return request('/knowledge/upload', { method: 'POST', body: form })
  },
  uploadKnowledgeBatch: (files, metadata = {}) => {
    const form = new FormData()
    Array.from(files || []).forEach(file => form.append('files', file))
    Object.entries(metadata).forEach(([key, value]) => {
      if (value !== undefined && value !== null) form.append(key, Array.isArray(value) ? value.join('、') : value)
    })
    return request('/knowledge/upload/batch', { method: 'POST', body: form })
  },
  generateKnowledgeGraph: (payload) => request('/knowledge-graph/generate', { method: 'POST', body: payload }),
  generateKnowledgeGraphStream: (payload, handlers = {}) => streamRequest('/knowledge-graph/generate/stream', payload, handlers),
  currentKnowledgeGraph: () => request('/knowledge-graph/current'),
  exportMarkdown: (title, content) => exportRequest('/export/markdown', title, content, '.md'),
  exportReport: (title, content) => exportRequest('/export/report', title, content, '.md'),
  exportPptOutline: (title, content) => exportRequest('/export/ppt-outline', title, content, '.md'),
  exportPptx: (title, content) => exportRequest('/export/pptx', title, content, '.pptx'),
  exportPdf: (title, content) => exportRequest('/export/pdf', title, content, '.pdf'),
  exportNarration: (title, content) => exportRequest('/export/narration', title, content, '.md'),
  exportAudio: (title, content) => exportRequest('/export/audio', title, content, '.md'),
  downloadExportResult,
  getLlmSettings: () => request('/settings/llm'),
  saveLlmSettings: (payload) => request('/settings/llm', { method: 'POST', body: payload }),
  testLlmSettings: (payload) => request('/settings/llm/test', { method: 'POST', body: payload }),
  getIflytekSettings: () => request('/settings/iflytek'),
  saveIflytekSettings: (payload) => request('/settings/iflytek', { method: 'POST', body: payload }),
  testIflytekService: (service, config = {}) => request('/settings/iflytek/test', { method: 'POST', body: { service, config } }),
  sessionCurrent: () => request('/session/current'),
  sessionSave: (state) => request('/session/save', { method: 'POST', body: { state } }),
  sessionReset: () => request('/session/reset', { method: 'POST', body: {} }),
  downloadUrl
}

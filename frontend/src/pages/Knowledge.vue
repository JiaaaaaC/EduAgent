<template>
  <div class="knowledge-page">
    <header class="page-heading">
      <div>
        <span class="kicker">Knowledge Workspace</span>
        <h1>知识库管理</h1>
        <p>按学科、课程与章节组织资料，通过关键词和语义检索精准调取知识片段，并保留来源位置与历史版本。</p>
      </div>
      <button class="btn secondary" :disabled="loading" @click="refreshAll">
        <RefreshCw :size="17" /> {{ loading ? '刷新中' : '刷新数据' }}
      </button>
    </header>

    <div v-if="notice" class="notice success"><CheckCircle2 :size="18" />{{ notice }}</div>
    <div v-if="error" class="notice error"><CircleAlert :size="18" />{{ error }}</div>

    <section class="stats-band" aria-label="知识库统计">
      <div class="stat"><Files :size="20" /><strong>{{ stats.documents }}</strong><span>资料总数</span></div>
      <div class="stat"><Layers3 :size="20" /><strong>{{ stats.chunks }}</strong><span>知识片段</span></div>
      <div class="stat"><Library :size="20" /><strong>{{ stats.subjects }}</strong><span>覆盖学科</span></div>
      <div class="stat"><DatabaseZap :size="20" /><strong>{{ stats.indexed }}</strong><span>已建立索引</span></div>
      <div class="stat"><Star :size="20" /><strong>{{ stats.favorites }}</strong><span>收藏资料</span></div>
    </section>

    <section class="upload-band">
      <div class="section-title">
        <div><span class="kicker">Import & Parse</span><h2>资料导入与自动解析</h2></div>
        <div class="status-legend"><span>待解析</span><span>解析中</span><span>已分块</span><span class="active">已索引</span></div>
      </div>
      <div
        class="drop-zone"
        :class="{ dragging }"
        @dragover.prevent="dragging = true"
        @dragleave.prevent="dragging = false"
        @drop.prevent="handleDrop"
      >
        <UploadCloud :size="28" />
        <div><strong>拖拽多个文件到此处</strong><small>Word、PDF、TXT、Markdown、PPTX、Excel、图片 OCR、代码文件</small></div>
        <label class="file-button">选择文件<input type="file" multiple :accept="acceptedTypes" @change="selectFiles" /></label>
        <label class="file-button subtle">导入文件夹<input type="file" multiple webkitdirectory directory @change="selectFiles" /></label>
      </div>
      <div v-if="pendingFiles.length" class="pending-files">
        <span v-for="file in pendingFiles" :key="`${file.name}-${file.size}`">{{ file.name }}</span>
        <button class="icon-button" title="清空待上传文件" @click="pendingFiles = []"><X :size="16" /></button>
      </div>
      <div class="metadata-grid">
        <label>目标目录<select v-model="uploadMeta.folder_id"><option v-for="folder in folders" :key="folder.id" :value="folder.id">{{ folderIndent(folder) }}{{ folder.name }}</option></select></label>
        <label>学科<input v-model="uploadMeta.subject" placeholder="如：数字电子技术" /></label>
        <label>课程<input v-model="uploadMeta.course" placeholder="如：数字逻辑" /></label>
        <label>项目 / 章节<input v-model="uploadMeta.project" placeholder="如：第 3 章 组合逻辑" /></label>
        <label>知识主题<input v-model="uploadMeta.topic" placeholder="当前学习主题" /></label>
        <label>标签<input v-model="uploadMeta.tags" placeholder="实验、重点、题库" /></label>
        <label>难度<select v-model="uploadMeta.difficulty"><option>基础</option><option>中等</option><option>提高</option></select></label>
        <label>知识库范围<select v-model="uploadMeta.scope"><option value="private">个人私有库</option><option value="class">班级共享库</option><option value="group">小组协作库</option></select></label>
        <label>权限<select v-model="uploadMeta.permission"><option value="edit">可编辑</option><option value="read">只读</option></select></label>
        <button class="btn primary upload-action" :disabled="uploading || !pendingFiles.length" @click="uploadFiles">
          <LoaderCircle v-if="uploading" class="spin" :size="18" /><UploadCloud v-else :size="18" />
          {{ uploading ? uploadProgress : `解析并索引 ${pendingFiles.length || ''} 个文件` }}
        </button>
      </div>
    </section>

    <section class="library-workspace">
      <aside class="folder-pane">
        <div class="pane-heading"><div><span class="kicker">Directory</span><h2>学科目录</h2></div><button class="icon-button" title="新建目录" @click="createFolder"><FolderPlus :size="18" /></button></div>
        <button class="folder-row" :class="{ selected: !filters.folder_id }" @click="selectFolder('')"><Library :size="17" /><span>全部资料</span><b>{{ stats.documents }}</b></button>
        <div v-for="folder in folders" :key="folder.id" class="folder-wrap">
          <button class="folder-row" :class="{ selected: filters.folder_id === folder.id }" :style="{ paddingLeft: `${12 + (folder.level - 1) * 18}px` }" @click="selectFolder(folder.id)">
            <FolderClosed :size="17" /><span>{{ folder.name }}</span><b>{{ folder.document_count || 0 }}</b>
          </button>
          <div v-if="filters.folder_id === folder.id" class="folder-actions">
            <button @click="renameFolder(folder)">重命名</button><button v-if="!isRootFolder(folder)" @click="removeFolder(folder)">删除</button>
          </div>
        </div>
      </aside>

      <div class="document-pane">
        <div class="pane-heading"><div><span class="kicker">Materials</span><h2>资料列表</h2></div><span>{{ filteredDocs.length }} 项</span></div>
        <div class="filter-line">
          <input v-model="documentQuery" placeholder="筛选文件名、课程或主题" />
          <select v-model="filters.scope"><option value="">全部范围</option><option value="private">个人</option><option value="class">班级</option><option value="group">小组</option></select>
          <select v-model="filters.file_type"><option value="">全部格式</option><option v-for="type in fileTypes" :key="type" :value="type">{{ type.toUpperCase() }}</option></select>
        </div>
        <div v-if="loading && !docs.length" class="empty-state"><LoaderCircle class="spin" :size="28" /><strong>正在读取资料</strong></div>
        <div v-else-if="!filteredDocs.length" class="empty-state"><FileQuestion :size="30" /><strong>当前目录暂无资料</strong><span>可拖拽文件上传，或切换到其他目录。</span></div>
        <div v-else class="document-list">
          <article v-for="doc in filteredDocs" :key="doc.document_id || doc.id" class="document-row" :class="{ selected: selectedDocument?.id === doc.id }" @click="openDocument(doc)">
            <div class="file-icon">{{ fileBadge(doc.file_type) }}</div>
            <div class="document-main">
              <div class="document-title"><strong>{{ doc.title }}</strong><span :class="['index-state', statusClass(doc.index_status)]">{{ doc.index_status || '已索引' }}</span></div>
              <p>{{ doc.subject || '未分类学科' }} / {{ doc.course || doc.topic || '课程资料' }} · {{ doc.topic }}</p>
              <div class="document-meta"><span>{{ doc.filename || doc.source }}</span><span>{{ doc.chunk_count || 1 }} 个片段</span><span>{{ formatDate(doc.updated_at || doc.created_at) }}</span><span>{{ scopeText(doc.scope) }} · {{ permissionText(doc.permission) }}</span></div>
              <div class="tag-line"><span v-for="tag in doc.tags || []" :key="tag">{{ tag }}</span></div>
            </div>
            <div class="row-actions" @click.stop>
              <button class="icon-button" :title="doc.favorite ? '取消收藏' : '收藏'" @click="toggleFavorite(doc)"><Star :size="17" :fill="doc.favorite ? 'currentColor' : 'none'" /></button>
              <button class="icon-button" title="更多资料操作" @click="openDocument(doc)"><MoreHorizontal :size="18" /></button>
            </div>
          </article>
        </div>
      </div>

      <aside class="detail-pane">
        <template v-if="selectedDocument">
          <span class="kicker">Source Detail</span><h2>{{ selectedDocument.title }}</h2>
          <dl class="source-facts">
            <div><dt>来源文件</dt><dd>{{ selectedDocument.filename || selectedDocument.source }}</dd></div>
            <div><dt>学科 / 课程</dt><dd>{{ selectedDocument.subject || '未分类' }} / {{ selectedDocument.course || '未分类' }}</dd></div>
            <div><dt>审核状态</dt><dd>{{ selectedDocument.review_status || '待审核' }}</dd></div>
            <div><dt>当前版本</dt><dd>V{{ selectedDocument.current_version || 1 }}</dd></div>
          </dl>
          <div class="detail-actions">
            <button @click="renameDocument(selectedDocument)"><Pencil :size="15" />重命名</button>
            <button @click="moveDocument(selectedDocument)"><FolderInput :size="15" />移动</button>
            <button @click="editTags(selectedDocument)"><Tags :size="15" />标签</button>
            <button @click="editAccess(selectedDocument)"><ShieldCheck :size="15" />范围权限</button>
            <button @click="loadVersions(selectedDocument)"><History :size="15" />版本</button>
            <label class="detail-upload"><Upload :size="15" />新版本<input type="file" :accept="acceptedTypes" @change="uploadVersion" /></label>
            <button @click="reindex(selectedDocument)"><RefreshCcw :size="15" />重建索引</button>
            <button v-if="selectedDocument.is_uploaded" class="danger" @click="deleteDocument(selectedDocument)"><Trash2 :size="15" />删除</button>
          </div>
          <div v-if="versions.length" class="versions">
            <h3>历史版本</h3>
            <div v-for="version in versions" :key="version.id"><span>V{{ version.version_number }} · {{ formatDate(version.created_at) }}</span><button v-if="version.version_number !== selectedDocument.current_version" @click="rollback(selectedDocument, version.version_number)">回滚</button></div>
          </div>
          <div v-if="sourceDetail" class="source-preview">
            <h3>{{ sourceDetail.chunk?.knowledge_point || '原文定位' }}</h3>
            <span class="location"><MapPin :size="14" />{{ sourceDetail.location }}</span>
            <p>{{ sourceDetail.chunk?.content || '请选择检索结果查看命中片段与上下文。' }}</p>
          </div>
          <div v-else class="chunk-preview">
            <h3>知识片段预览</h3>
            <button v-for="chunk in selectedDocument.chunks?.slice(0, 5) || []" :key="chunk.id" @click="selectLocalChunk(chunk)"><strong>{{ chunk.knowledge_point }}</strong><span>{{ chunk.content.slice(0, 90) }}...</span></button>
          </div>
        </template>
        <div v-else class="empty-state"><PanelRightOpen :size="30" /><strong>选择一条资料</strong><span>在此查看来源、片段、版本和管理操作。</span></div>
      </aside>
    </section>

    <section class="search-band">
      <div class="section-title"><div><span class="kicker">Hybrid Retrieval</span><h2>智能检索与精准调取</h2></div><span class="retrieval-note">无外部 embedding 时自动使用本地语义向量与关键词索引</span></div>
      <div class="search-controls">
        <Search :size="19" />
        <input v-model="searchForm.query" :placeholder="`检索 ${uploadMeta.topic || '当前主题'} 的概念、公式、题目或实验`" @keyup.enter="search" />
        <select v-model="searchForm.mode"><option value="hybrid">混合检索</option><option value="keyword">关键词全文</option><option value="semantic">向量语义</option></select>
        <button class="btn primary" :disabled="searching || !searchForm.query.trim()" @click="search"><LoaderCircle v-if="searching" class="spin" :size="17" /><Search v-else :size="17" />{{ searching ? '检索中' : '开始检索' }}</button>
      </div>
      <div class="advanced-filters">
        <input v-model="searchForm.subject" placeholder="学科筛选" /><input v-model="searchForm.course" placeholder="课程筛选" /><input v-model="searchForm.topic" placeholder="主题筛选" />
        <select v-model="searchForm.scope"><option value="">全部知识库</option><option value="private">个人私有库</option><option value="class">班级共享库</option><option value="group">小组协作库</option></select>
      </div>
      <div class="results-toolbar"><span>找到 {{ results.length }} 个相关片段，已选择 {{ selectedChunks.length }} 个</span><div><select v-model="exportFormat"><option value="markdown">Markdown</option><option value="word">Word</option><option value="review">复习笔记</option><option value="resource">学习资料</option></select><button class="btn secondary" :disabled="!selectedChunks.length || exporting" @click="exportSelected"><Download :size="16" />{{ exporting ? '导出中' : '导出所选' }}</button></div></div>
      <div v-if="searching && !results.length" class="empty-state"><LoaderCircle class="spin" :size="28" /><strong>正在匹配关键词与语义向量</strong></div>
      <div v-else-if="!results.length" class="empty-state"><ScanSearch :size="30" /><strong>输入问题或关键词开始调取</strong><span>结果将展示知识点、页码或行号、相似度、命中片段和上下文。</span></div>
      <div v-else class="result-list">
        <article v-for="item in results" :key="item.id" class="result-row">
          <input type="checkbox" :checked="isChunkSelected(item)" @change="toggleChunk(item)" />
          <div class="result-content">
            <div class="result-head"><strong>{{ item.knowledge_point || item.title }}</strong><span>{{ Math.round((item.similarity || 0) * 100) }}% 匹配</span></div>
            <p>{{ item.snippet }}</p>
            <div class="result-source"><FileText :size="14" />{{ item.filename || item.title }}<MapPin :size="14" />{{ item.location }}<span>{{ item.source }}</span></div>
          </div>
          <button class="locate-button" @click="locateSource(item)">定位原文<ArrowRight :size="15" /></button>
        </article>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import {
  ArrowRight, CheckCircle2, CircleAlert, DatabaseZap, Download, FileQuestion, Files, FileText,
  FolderClosed, FolderInput, FolderPlus, History, Layers3, Library, LoaderCircle, MapPin,
  MoreHorizontal, PanelRightOpen, Pencil, RefreshCcw, RefreshCw, ScanSearch, Search, Star,
  ShieldCheck, Tags, Trash2, Upload, UploadCloud, X
} from 'lucide-vue-next'
import { api } from '../api/client'
import { useLearningStore } from '../stores/learningStore'

const learningStore = useLearningStore()
const storeState = learningStore.state
const acceptedTypes = '.docx,.pdf,.txt,.md,.pptx,.xlsx,.csv,.png,.jpg,.jpeg,.py,.js,.ts,.vue,.java,.c,.cpp,.sql,.html,.css,.json,.yaml,.yml'
const loading = ref(false)
const uploading = ref(false)
const uploadProgress = ref('解析中')
const searching = ref(false)
const exporting = ref(false)
const dragging = ref(false)
const error = ref('')
const notice = ref('')
const pendingFiles = ref([])
const folders = ref([])
const docs = ref([])
const results = ref([])
const selectedChunks = ref([])
const selectedDocument = ref(null)
const sourceDetail = ref(null)
const versions = ref([])
const exportFormat = ref('markdown')
const documentQuery = ref('')
const stats = reactive({ documents: 0, chunks: 0, subjects: 0, indexed: 0, favorites: 0 })
const filters = reactive({ folder_id: '', scope: '', file_type: '' })
const uploadMeta = reactive({
  folder_id: 'folder_private', subject: storeState.profile?.major || '', course: storeState.course || '',
  project: '', topic: storeState.topic || '课程资料', tags: '', difficulty: '中等', scope: 'private', permission: 'edit'
})
const searchForm = reactive({ query: storeState.topic || '', mode: 'hybrid', subject: '', course: '', topic: '', scope: '' })

const fileTypes = computed(() => [...new Set(docs.value.map(item => item.file_type).filter(Boolean))])
const filteredDocs = computed(() => {
  const term = documentQuery.value.trim().toLowerCase()
  return docs.value.filter(item => {
    if (filters.folder_id && item.folder_id !== filters.folder_id) return false
    if (filters.scope && item.scope !== filters.scope) return false
    if (filters.file_type && item.file_type !== filters.file_type) return false
    if (!term) return true
    return `${item.title} ${item.filename} ${item.subject} ${item.course} ${item.topic}`.toLowerCase().includes(term)
  })
})

function clearMessages() { error.value = ''; notice.value = '' }
function formatDate(value) { return value ? String(value).replace('T', ' ').slice(0, 16) : '系统内置' }
function folderIndent(folder) { return folder.level > 1 ? `${'　'.repeat(folder.level - 1)}└ ` : '' }
function isRootFolder(folder) { return ['folder_private', 'folder_class', 'folder_group', 'folder_questions'].includes(folder.id) }
function scopeText(value) { return ({ private: '个人', class: '班级', group: '小组' })[value] || '个人' }
function permissionText(value) { return value === 'read' ? '只读' : '可编辑' }
function fileBadge(type = '') { return ({ pdf: 'PDF', docx: 'DOC', pptx: 'PPT', xlsx: 'XLS', md: 'MD' })[type] || String(type || 'DOC').slice(0, 4).toUpperCase() }
function statusClass(value = '') { return value.includes('失败') ? 'failed' : value.includes('待') ? 'pending' : 'ready' }

function mockFallback() {
  const topic = storeState.topic || '当前课程'
  docs.value = [{ id: 'mock-doc', document_id: 'mock-doc', title: `${topic}课程示例资料`, filename: `${topic}_讲义.md`, subject: storeState.profile?.major || '示例学科', course: storeState.course || '示例课程', topic, file_type: 'md', source: '系统 Mock 资料', scope: 'private', permission: 'read', tags: ['示例', topic], chunk_count: 3, index_status: '已索引', review_status: '已审核', is_uploaded: false }]
  Object.assign(stats, { documents: 1, chunks: 3, subjects: 1, indexed: 1, favorites: 0 })
}

async function refreshAll() {
  loading.value = true; clearMessages()
  try {
    const [statsRes, folderRes, documentRes] = await Promise.all([api.knowledgeStats(), api.knowledgeFolders(), api.knowledgeList()])
    Object.assign(stats, statsRes)
    folders.value = folderRes.items || []
    docs.value = documentRes.items || []
    if (!folders.value.some(item => item.id === uploadMeta.folder_id)) uploadMeta.folder_id = folders.value[0]?.id || 'folder_private'
    if (selectedDocument.value) {
      const current = docs.value.find(item => (item.document_id || item.id) === (selectedDocument.value.document_id || selectedDocument.value.id))
      if (current) selectedDocument.value = { ...selectedDocument.value, ...current }
    }
  } catch (cause) {
    error.value = `知识库接口暂不可用，已切换到演示资料：${cause.message || '请求失败'}`
    mockFallback()
  } finally { loading.value = false }
}

function selectFiles(event) { pendingFiles.value = Array.from(event.target.files || []); event.target.value = '' }
function handleDrop(event) { dragging.value = false; pendingFiles.value = Array.from(event.dataTransfer?.files || []) }

async function uploadFiles() {
  if (!pendingFiles.value.length || uploading.value) return
  uploading.value = true; clearMessages(); uploadProgress.value = `正在解析 0 / ${pendingFiles.value.length}`
  try {
    const response = await api.uploadKnowledgeBatch(pendingFiles.value, uploadMeta)
    notice.value = `${response.message}，已完成分块和索引。${response.errors?.length ? `另有 ${response.errors.length} 个文件解析失败。` : ''}`
    pendingFiles.value = []
    await refreshAll()
  } catch (cause) { error.value = cause.message || '资料导入失败，请检查文件格式' }
  finally { uploading.value = false }
}

async function createFolder() {
  const name = window.prompt('请输入目录名称（可按“学科—课程—章节”逐级建立）')
  if (!name?.trim()) return
  clearMessages()
  try {
    await api.createKnowledgeFolder({ name: name.trim(), parent_id: filters.folder_id || null, subject: uploadMeta.subject, course: uploadMeta.course, scope: uploadMeta.scope })
    notice.value = '目录已创建'; await refreshAll()
  } catch (cause) { error.value = cause.message || '目录创建失败' }
}
async function renameFolder(folder) {
  const name = window.prompt('新的目录名称', folder.name)
  if (!name?.trim() || name.trim() === folder.name) return
  try { await api.updateKnowledgeFolder(folder.id, { name: name.trim() }); notice.value = '目录已重命名'; await refreshAll() } catch (cause) { error.value = cause.message }
}
async function removeFolder(folder) {
  if (!window.confirm(`确定删除空目录“${folder.name}”吗？`)) return
  try { await api.deleteKnowledgeFolder(folder.id); filters.folder_id = ''; notice.value = '目录已删除'; await refreshAll() } catch (cause) { error.value = cause.message }
}
function selectFolder(folderId) { filters.folder_id = folderId; uploadMeta.folder_id = folderId || uploadMeta.folder_id }

async function openDocument(doc) {
  versions.value = []; sourceDetail.value = null
  const id = doc.document_id || doc.id
  if (String(id).startsWith('mock') || typeof id === 'number') { selectedDocument.value = doc; return }
  try { selectedDocument.value = await api.knowledgeDocument(id) } catch { selectedDocument.value = doc }
}
async function patchDocument(doc, payload, message) {
  const id = doc.document_id || doc.id
  try { selectedDocument.value = await api.updateKnowledgeDocument(id, payload); notice.value = message; await refreshAll() } catch (cause) { error.value = cause.message }
}
function toggleFavorite(doc) { patchDocument(doc, { favorite: !doc.favorite }, doc.favorite ? '已取消收藏' : '已加入收藏') }
function renameDocument(doc) { const title = window.prompt('资料标题', doc.title); if (title?.trim() && title.trim() !== doc.title) patchDocument(doc, { title: title.trim() }, '资料已重命名') }
function editTags(doc) { const tags = window.prompt('使用顿号或逗号分隔标签', (doc.tags || []).join('、')); if (tags !== null) patchDocument(doc, { tags }, '标签已更新') }
function editAccess(doc) {
  const scope = window.prompt('知识库范围：private（个人）/ class（班级）/ group（小组）', doc.scope || 'private')
  if (!['private', 'class', 'group'].includes(scope)) return
  const permission = window.prompt('权限：read（只读）/ edit（可编辑）', doc.permission || 'edit')
  if (!['read', 'edit'].includes(permission)) return
  patchDocument(doc, { scope, permission }, '知识库范围和权限已更新')
}
function moveDocument(doc) {
  const choices = folders.value.map((folder, index) => `${index + 1}. ${folder.name}`).join('\n')
  const selected = Number(window.prompt(`输入目标目录序号：\n${choices}`)) - 1
  if (folders.value[selected]) patchDocument(doc, { folder_id: folders.value[selected].id }, `已移动到 ${folders.value[selected].name}`)
}
async function loadVersions(doc) { try { const response = await api.knowledgeVersions(doc.document_id || doc.id); versions.value = response.items || [] } catch (cause) { error.value = cause.message } }
async function uploadVersion(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file || !selectedDocument.value) return
  try {
    const response = await api.uploadKnowledgeVersion(selectedDocument.value.document_id || selectedDocument.value.id, file)
    notice.value = `新版本 V${response.version_number} 已解析并建立索引`
    await openDocument(selectedDocument.value)
    await loadVersions(selectedDocument.value)
    await refreshAll()
  } catch (cause) { error.value = cause.message || '新版本上传失败' }
}
async function rollback(doc, version) { if (!window.confirm(`确定回滚到 V${version} 吗？`)) return; try { selectedDocument.value = await api.rollbackKnowledgeVersion(doc.document_id || doc.id, version); notice.value = `已回滚到 V${version}`; await loadVersions(selectedDocument.value) } catch (cause) { error.value = cause.message } }
async function reindex(doc) { clearMessages(); try { const response = await api.reindexKnowledgeDocument(doc.document_id || doc.id); notice.value = `${response.message}，共 ${response.chunks} 个片段`; await refreshAll() } catch (cause) { error.value = cause.message } }
async function deleteDocument(doc) { if (!window.confirm('确定要删除该资料及其历史版本、知识片段和检索索引吗？')) return; try { await api.deleteKnowledge(doc.document_id || doc.id); selectedDocument.value = null; notice.value = '资料及关联索引已删除'; await refreshAll() } catch (cause) { error.value = cause.message } }

function searchPayload() {
  return { query: searchForm.query, top_k: 16, mode: searchForm.mode, subject: searchForm.subject, course: searchForm.course, topic: searchForm.topic, folder_id: filters.folder_id, scopes: searchForm.scope ? [searchForm.scope] : [], file_types: filters.file_type ? [filters.file_type] : [] }
}
async function search() {
  if (!searchForm.query.trim() || searching.value) return
  searching.value = true; clearMessages()
  try { const response = await api.knowledgeSearch(searchPayload()); results.value = response.items || []; notice.value = `检索完成，共命中 ${results.value.length} 个可追溯片段` }
  catch (cause) { error.value = `检索失败，保留当前页面内容：${cause.message || '接口异常'}` }
  finally { searching.value = false }
}
function isChunkSelected(item) { return selectedChunks.value.some(chunk => chunk.id === item.id) }
function toggleChunk(item) { selectedChunks.value = isChunkSelected(item) ? selectedChunks.value.filter(chunk => chunk.id !== item.id) : [...selectedChunks.value, item] }
async function locateSource(item) {
  const doc = docs.value.find(candidate => String(candidate.document_id || candidate.id) === String(item.document_id))
  if (doc) await openDocument(doc)
  try { sourceDetail.value = await api.knowledgeSource(item.document_id, item.chunk_id); document.querySelector('.detail-pane')?.scrollIntoView({ behavior: 'smooth', block: 'center' }) }
  catch { sourceDetail.value = { location: item.location, chunk: { knowledge_point: item.knowledge_point, content: item.context || item.snippet } } }
}
function selectLocalChunk(chunk) { sourceDetail.value = { location: chunk.page_number ? `第 ${chunk.page_number} 页` : chunk.line_start ? `第 ${chunk.line_start}-${chunk.line_end || chunk.line_start} 行` : `片段 ${chunk.chunk_index}`, chunk } }
async function exportSelected() {
  exporting.value = true; clearMessages()
  try { const result = await api.exportKnowledgeChunks(selectedChunks.value, exportFormat.value, `${uploadMeta.topic || '课程'}知识精选`); await api.downloadExportResult(result, result.filename); notice.value = '所选知识片段已生成并开始下载' }
  catch (cause) { error.value = cause.message || '知识片段导出失败' }
  finally { exporting.value = false }
}

onMounted(async () => {
  try { await learningStore.hydrateRemote(api) } catch { /* Local state remains usable. */ }
  uploadMeta.topic = storeState.topic || uploadMeta.topic
  uploadMeta.course = storeState.course || uploadMeta.course
  searchForm.query = storeState.topic || searchForm.query
  await refreshAll()
})
</script>

<style scoped>
.knowledge-page{display:grid;gap:18px;color:#1f2937}.page-heading,.section-title,.pane-heading,.results-toolbar{display:flex;align-items:flex-start;justify-content:space-between;gap:16px}.page-heading h1{font-size:34px;margin:4px 0 8px}.page-heading p{max-width:900px;margin:0;color:#64748b}.kicker{color:#5570d8;font-weight:750;font-size:13px}.btn,.file-button{height:42px;border:1px solid #cfd9f4;border-radius:8px;padding:0 16px;display:inline-flex;align-items:center;justify-content:center;gap:8px;font-weight:700;background:white;color:#3559c7;cursor:pointer}.btn.primary{background:#5671d8;color:white;border-color:#5671d8}.btn.secondary,.file-button.subtle{background:#f7f9fd}.btn:disabled{opacity:.55;cursor:not-allowed}.icon-button{width:34px;height:34px;border:0;background:transparent;color:#63708a;display:grid;place-items:center;border-radius:7px;cursor:pointer}.icon-button:hover{background:#edf2fc;color:#3f5fc8}.notice{display:flex;gap:8px;align-items:center;padding:12px 14px;border-radius:7px;border:1px solid}.notice.success{background:#eff9f2;border-color:#cdebd4;color:#3c7750}.notice.error{background:#fff3f3;border-color:#f0cccc;color:#a94b4b}.stats-band{display:grid;grid-template-columns:repeat(5,minmax(130px,1fr));background:#fff;border:1px solid #e5eaf2;border-radius:8px}.stat{padding:18px;display:grid;grid-template-columns:auto 1fr;gap:3px 10px;border-right:1px solid #e9edf4}.stat:last-child{border:0}.stat svg{grid-row:1/3;color:#6680d8}.stat strong{font-size:24px}.stat span{color:#64748b;font-size:13px}.upload-band,.search-band,.library-workspace{background:#fff;border:1px solid #e5eaf2;border-radius:8px;padding:20px}.section-title h2,.pane-heading h2,.detail-pane h2{margin:3px 0 0;font-size:21px}.status-legend{display:flex;gap:7px;flex-wrap:wrap}.status-legend span{font-size:12px;padding:5px 9px;border-radius:12px;background:#f1f4f8;color:#718096}.status-legend .active{background:#e9f7ed;color:#4d8a5c}.drop-zone{margin-top:15px;min-height:86px;border:1.5px dashed #b9c8e8;background:#f8faff;display:flex;align-items:center;gap:15px;padding:16px;border-radius:8px}.drop-zone.dragging{border-color:#5570d8;background:#eef3ff}.drop-zone>svg{color:#5570d8}.drop-zone>div{display:grid;gap:4px;flex:1}.drop-zone small{color:#718096}.file-button{position:relative;overflow:hidden}.file-button input{position:absolute;inset:0;opacity:0;cursor:pointer}.pending-files,.tag-line{display:flex;gap:7px;flex-wrap:wrap;margin-top:10px}.pending-files span,.tag-line span{background:#eef3fc;color:#4762bd;padding:5px 9px;border-radius:5px;font-size:12px}.metadata-grid{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:15px}.metadata-grid label{display:grid;gap:6px;font-size:12px;color:#64748b}.metadata-grid input,.metadata-grid select,.filter-line input,.filter-line select,.search-controls input,.search-controls select,.advanced-filters input,.advanced-filters select,.results-toolbar select{height:40px;border:1px solid #dfe5ef;border-radius:7px;background:#fff;padding:0 10px;color:#283548;min-width:0}.upload-action{align-self:end}.library-workspace{padding:0;display:grid;grid-template-columns:230px minmax(480px,1fr) 330px;min-height:620px;overflow:hidden}.folder-pane,.document-pane,.detail-pane{padding:18px;min-width:0}.folder-pane{border-right:1px solid #e6ebf2;background:#fafbfd}.detail-pane{border-left:1px solid #e6ebf2;background:#fbfcfe}.folder-row{width:100%;border:0;background:transparent;border-radius:7px;padding:10px 12px;display:flex;gap:9px;align-items:center;color:#536078;cursor:pointer;text-align:left}.folder-row span{flex:1}.folder-row b{font-size:11px;background:#edf1f7;padding:2px 6px;border-radius:8px}.folder-row.selected,.folder-row:hover{background:#eaf0fc;color:#3859bf}.folder-actions{display:flex;gap:4px;padding:0 8px 7px}.folder-actions button{border:0;background:transparent;color:#6b7a91;font-size:11px;cursor:pointer}.filter-line{display:grid;grid-template-columns:1fr 100px 100px;gap:8px;margin:14px 0}.document-list{display:grid;gap:8px;max-height:540px;overflow:auto;padding-right:4px}.document-row{display:grid;grid-template-columns:48px 1fr auto;gap:12px;padding:13px;border:1px solid #e5eaf2;border-radius:8px;cursor:pointer}.document-row:hover,.document-row.selected{border-color:#b9c8ee;background:#f8faff}.file-icon{width:44px;height:44px;border-radius:7px;background:#eaf0fc;color:#4764c8;display:grid;place-items:center;font-size:11px;font-weight:800}.document-title{display:flex;gap:8px;align-items:center}.document-title strong{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.document-main p{margin:5px 0;color:#5e6b80;font-size:13px}.document-meta{display:flex;gap:10px;flex-wrap:wrap;font-size:11px;color:#8490a4}.index-state{font-size:10px;border-radius:8px;padding:3px 7px}.index-state.ready{background:#e7f6eb;color:#48835a}.index-state.pending{background:#fff5dc;color:#94650d}.index-state.failed{background:#fdeaea;color:#a74a4a}.row-actions{display:flex}.empty-state{min-height:170px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:9px;color:#7b879b;text-align:center}.source-facts{display:grid;gap:0;margin:16px 0}.source-facts div{display:grid;grid-template-columns:90px 1fr;padding:9px 0;border-bottom:1px solid #e8edf4}.source-facts dt{color:#7a879a}.source-facts dd{margin:0;word-break:break-word}.detail-actions{display:grid;grid-template-columns:repeat(2,1fr);gap:7px}.detail-actions button,.versions button{height:34px;border:1px solid #dce4f0;background:#fff;border-radius:7px;color:#4a5c78;display:flex;align-items:center;justify-content:center;gap:6px;cursor:pointer}.detail-actions .danger{color:#a64d4d}.versions,.source-preview,.chunk-preview{margin-top:18px;border-top:1px solid #e5eaf2;padding-top:14px}.versions h3,.source-preview h3,.chunk-preview h3{font-size:15px;margin:0 0 10px}.versions>div{display:flex;justify-content:space-between;align-items:center;padding:7px 0;font-size:12px}.versions button{height:28px;padding:0 8px}.source-preview p{font-size:13px;line-height:1.75;color:#4e5d74;max-height:250px;overflow:auto}.location{display:flex;gap:4px;align-items:center;color:#6076bd;font-size:12px}.chunk-preview button{display:grid;gap:4px;width:100%;text-align:left;border:0;border-bottom:1px solid #e8edf4;background:transparent;padding:9px 0;cursor:pointer}.chunk-preview span{font-size:12px;color:#7b879a}.retrieval-note{color:#77849a;font-size:12px}.search-controls{display:grid;grid-template-columns:auto minmax(300px,1fr) 130px auto;align-items:center;gap:10px;margin-top:15px;border:1px solid #cfd9ec;border-radius:8px;padding:8px 10px}.search-controls input,.search-controls select{border:0}.advanced-filters{display:grid;grid-template-columns:repeat(4,1fr);gap:9px;margin-top:10px}.results-toolbar{align-items:center;margin:16px 0 8px;color:#65738a;font-size:13px}.results-toolbar>div{display:flex;gap:8px}.result-list{display:grid;gap:8px}.result-row{display:grid;grid-template-columns:auto 1fr auto;gap:12px;align-items:start;border-top:1px solid #e7ebf2;padding:14px 4px}.result-content p{margin:7px 0;color:#536178;line-height:1.65}.result-head{display:flex;justify-content:space-between}.result-head span{color:#4b68ca;font-size:12px}.result-source{display:flex;gap:6px;align-items:center;flex-wrap:wrap;color:#79869a;font-size:12px}.locate-button{align-self:center;border:0;background:transparent;color:#4764c8;display:flex;gap:4px;align-items:center;cursor:pointer}.spin{animation:spin 1s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}
@media(max-width:1200px){.library-workspace{grid-template-columns:210px 1fr}.detail-pane{grid-column:1/-1;border-left:0;border-top:1px solid #e6ebf2}.metadata-grid{grid-template-columns:repeat(3,1fr)}}
@media(max-width:760px){.page-heading,.section-title{display:grid}.stats-band{grid-template-columns:repeat(2,1fr)}.stat{border-bottom:1px solid #e9edf4}.drop-zone{flex-wrap:wrap}.metadata-grid,.advanced-filters{grid-template-columns:1fr 1fr}.library-workspace{grid-template-columns:1fr}.folder-pane{border-right:0;border-bottom:1px solid #e6ebf2}.search-controls{grid-template-columns:auto 1fr}.search-controls select,.search-controls button{grid-column:2}.result-row{grid-template-columns:auto 1fr}.locate-button{grid-column:2}.filter-line{grid-template-columns:1fr}.detail-pane{grid-column:auto}.stats-band .stat:last-child{grid-column:1/-1}}
.detail-upload{position:relative;overflow:hidden;font-size:13px;height:34px;border:1px solid #dce4f0;background:#fff;border-radius:7px;color:#4a5c78;display:flex;align-items:center;justify-content:center;gap:6px;cursor:pointer}.detail-upload input{position:absolute;inset:0;opacity:0;cursor:pointer}
</style>

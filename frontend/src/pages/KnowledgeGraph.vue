<template>
  <div class="grid two graph-layout">
    <section class="panel">
      <div class="button-row item-head">
        <div>
          <span class="kicker">Knowledge Graph</span>
          <h2>知识图谱</h2>
          <p class="muted">
            围绕当前学习主题展示前置知识、核心概念、公式结构、应用场景、易错点、
            练习任务和测评反馈之间的关系。
          </p>
        </div>
        <span class="badge purple">当前主题：{{ topic }}</span>
      </div>

      <div class="graph-tools">
        <label>
          学习主题
          <input v-model="topic" @keyup.enter="generate" />
        </label>
        <button class="btn primary-action-button" @click="generate" :disabled="loading">
          {{ loading ? '生成中...' : '生成知识图谱' }}
        </button>
        <button class="btn ghost" @click="resetView" :disabled="loading || !hasGraph">重置视图</button>
        <button class="export-btn export-button" @click="exportGraph" :disabled="exporting || !hasGraph">
          {{ exporting ? '导出中...' : '导出图谱' }}
        </button>
      </div>

      <div class="graph-action-bar">
        <button class="btn ghost" @click="toggleRelationLabels" :disabled="!hasGraph">
          {{ showRelationLabels ? '隐藏关系标签' : '显示关系标签' }}
        </button>
        <button class="btn ghost" @click="showCoreOnly" :disabled="!hasGraph">仅看核心知识</button>
        <button class="btn ghost" @click="showAllTypes" :disabled="!hasGraph">显示全部</button>
        <button class="btn ghost" @click="fitCanvas" :disabled="!hasGraph">适应画布</button>
      </div>

      <div class="button-row graph-filter-row">
        <button
          v-for="item in filterOptions"
          :key="item.type"
          class="chip-btn"
          :class="{ active: activeTypes.includes(item.type) }"
          @click="toggleType(item.type)"
        >
          <span :style="{ background: item.color }"></span>{{ item.label }}
        </button>
      </div>

      <div v-if="error" class="alert">{{ error }}</div>
      <div v-if="notice" class="status-box"><span class="dot"></span>{{ notice }}</div>

      <div class="graph-canvas">
        <div v-if="loading" class="empty-state">
          <strong>正在生成知识图谱...</strong>
          <p class="muted">{{ notice || '系统正在组织节点、关系和学习建议，请稍候。' }}</p>
        </div>
        <div v-else-if="hasGraph" class="graph-render-area">
          <div v-if="!visibleLinkCount" class="graph-link-warning">
            当前筛选下没有可显示的关系边，请点击“显示全部”或检查知识图谱数据格式。
          </div>
          <div class="graph-legend">
            <span v-for="item in filterOptions" :key="item.type">
              <i :style="{ background: item.color }"></i>{{ item.label }}
            </span>
          </div>
          <EChart
            ref="chartRef"
            :option="graphOption"
            debug-name="KnowledgeGraph"
            height="620px"
            @chart-click="selectNode"
            @chart-dblclick="focusNode"
            @chart-blank-click="clearSelection"
            @render-error="handleChartError"
          />
          <div v-if="chartError" class="graph-fallback-list">
            <div class="alert">图谱渲染失败，已切换为知识点列表视图。{{ chartError }}</div>
            <article v-for="item in graph.nodes" :key="item.id" class="graph-fallback-card" @click="selectedNode = item">
              <div class="button-row" style="justify-content:space-between">
                <strong>{{ item.name }}</strong>
                <span class="badge">{{ typeLabel(item.type) }}</span>
              </div>
              <p class="muted">{{ item.description }}</p>
              <div class="button-row">
                <span v-for="point in (item.key_points || []).slice(0, 4)" :key="point" class="tag">{{ point }}</span>
              </div>
              <p class="muted">小练习：{{ item.exercise || '用自己的话解释该知识点。' }}</p>
            </article>
          </div>
        </div>
        <div v-else class="empty-state">
          <strong>请点击生成知识图谱</strong>
          <p class="muted">输入学习主题后点击生成知识图谱，系统将展示前置知识、核心知识、公式结构、易错点和练习任务之间的关系。</p>
        </div>
      </div>
    </section>

    <aside class="panel detail-panel">
      <span class="kicker">Node Detail</span>
      <h3>{{ selectedNode?.label_name || selectedNode?.name || '节点详情' }}</h3>
      <p class="muted">
        {{ selectedNode?.description || '点击图谱节点后，在这里查看核心解释、公式结构、学习重点和小练习。' }}
      </p>

      <template v-if="selectedNode">
        <div class="doc-meta">
          <span>类型：{{ selectedNode.category_label || typeLabel(selectedNode.type) }}</span>
          <span>层级：{{ selectedNode.level ?? '-' }}</span>
        </div>

        <div class="graph-detail-card">
          <strong>关系路径</strong>
          <p class="relation-path">{{ relationPath }}</p>
        </div>

        <h3>公式或结构</h3>
        <div class="formula-card">{{ nodeFormula(selectedNode) }}</div>

        <h3>学习重点</h3>
        <div class="button-row">
          <span v-for="item in (selectedNode.key_points || [])" :key="item" class="tag">{{ item }}</span>
        </div>

        <h3>易错提醒</h3>
        <p class="risk">
          {{ (selectedNode.pitfalls || []).join('；') || '注意概念边界、适用条件和推导步骤。' }}
        </p>

        <h3>相关例题</h3>
        <p class="muted">{{ selectedNode.example || selectedNode.exercise || '用自己的话解释该节点与当前主题的关系，并补充一个例题。' }}</p>

        <h3>推荐练习</h3>
        <p class="muted">{{ selectedNode.exercise || '完成一道概念解释题和一道迁移应用题。' }}</p>

        <h3>与当前主题的关系</h3>
        <p class="muted">{{ selectedNode.relation_to_topic || '该节点是当前主题知识结构中的组成部分。' }}</p>

        <h3>关联节点</h3>
        <div class="related-list">
          <button v-for="item in relatedNodes" :key="item.id" @click="selectedNode = item">
            {{ item.name }}
          </button>
          <span v-if="!relatedNodes.length" class="muted">暂无直接关联节点</span>
        </div>
      </template>

      <h3>图谱摘要</h3>
      <p class="muted">{{ graph.summary || '图谱摘要将在生成后显示。' }}</p>

      <h3>关系类型</h3>
      <div class="button-row">
        <span v-for="edge in relationTags" :key="edge" class="tag">{{ edge }}</span>
      </div>
    </aside>
  </div>
</template>

<script setup>
import { computed, nextTick, onActivated, onMounted, ref, watch } from 'vue'
import { api } from '../api/client'
import EChart from '../components/EChart.vue'
import { useLearningStore } from '../stores/learningStore'

const learningStore = useLearningStore()
const storeState = learningStore.state
const topic = ref(storeState.topic || '傅里叶变换')
const graph = ref(storeState.knowledgeGraph || {})
const selectedNode = ref(null)
const loading = ref(false)
const exporting = ref(false)
const error = ref('')
const notice = ref('')
const chartError = ref('')
const chartRef = ref(null)
const renderNonce = ref(0)
const showRelationLabels = ref(true)
const focusNodeIds = ref(null)

const filterOptions = [
  { type: 'center', label: '中心主题', color: '#5B7CFA' },
  { type: 'basic', label: '前置知识', color: '#7FB3D5' },
  { type: 'core', label: '核心知识', color: '#8E9AE6' },
  { type: 'property', label: '公式/结构', color: '#B7A6E8' },
  { type: 'mistake', label: '易错点', color: '#F4B860' },
  { type: 'application', label: '应用场景', color: '#7BCB8F' },
  { type: 'task', label: '练习任务', color: '#E07A7A' },
  { type: 'feedback', label: '测评反馈', color: '#8AA0B4' },
]
const activeTypes = ref(filterOptions.map(item => item.type))

function normalizeNodeType(type = 'core') {
  const normalized = String(type || 'core')
  const aliases = {
    structure: 'core',
    method: 'core',
    tool: 'application',
    experiment: 'task',
    formula: 'property',
    rule: 'property',
    feedback: 'feedback',
    error: 'mistake'
  }
  const mapped = aliases[normalized] || normalized
  return filterOptions.some(item => item.type === mapped) ? mapped : 'core'
}

const hasGraph = computed(() => Array.isArray(graph.value.nodes) && graph.value.nodes.length > 0)
const relationTags = computed(() => [...new Set((graph.value.edges || []).map(edge => edge.relation).filter(Boolean))])
const visibleNodeIds = computed(() => new Set((graph.value.nodes || [])
  .filter(item => {
    if (focusNodeIds.value) return focusNodeIds.value.has(item.id)
    return item.type === 'center' || activeTypes.value.includes(item.type)
  })
  .map(item => item.id)))
const visibleLinkCount = computed(() => (graph.value.edges || [])
  .filter(edge => visibleNodeIds.value.has(edge.source) && visibleNodeIds.value.has(edge.target))
  .length)
const relatedNodes = computed(() => {
  if (!selectedNode.value?.graph_id && !selectedNode.value?.id) return []
  const selectedId = selectedNode.value.graph_id || selectedNode.value.id
  const ids = new Set()
  for (const edge of graph.value.edges || []) {
    if (edge.source === selectedId) ids.add(edge.target)
    if (edge.target === selectedId) ids.add(edge.source)
  }
  return (graph.value.nodes || []).filter(item => ids.has(item.id))
})
const relationPath = computed(() => {
  const selectedId = selectedNode.value?.graph_id || selectedNode.value?.id
  if (!selectedId) return '点击节点后显示它与当前主题的关系路径。'
  const nodeName = selectedNode.value.label_name || selectedNode.value.name
  if (selectedId === 'center') return nodeName
  const center = (graph.value.nodes || []).find(item => item.id === 'center')
  const edge = (graph.value.edges || []).find(item =>
    (item.source === selectedId && item.target === 'center') ||
    (item.target === selectedId && item.source === 'center')
  )
  if (edge) return `${nodeName} → ${edge.relation} → ${center?.name || graph.value.topic || topic.value}`
  const first = (graph.value.edges || []).find(item => item.source === selectedId || item.target === selectedId)
  if (!first) return `${nodeName} → ${graph.value.topic || topic.value}`
  const nextId = first.source === selectedId ? first.target : first.source
  const nextNode = (graph.value.nodes || []).find(item => item.id === nextId)
  return `${nodeName} → ${first.relation || '关联'} → ${nextNode?.name || graph.value.topic || topic.value}`
})

function typeLabel(type) {
  return filterOptions.find(item => item.type === type)?.label || type || '知识节点'
}

function node(id, name, type, description, keyPoints = [], pitfalls = [], exercise = '', extra = {}) {
  return {
    id,
    name,
    type,
    category: typeLabel(type),
    level: type === 'center' ? 0 : ['basic', 'core', 'property'].includes(type) ? 1 : 2,
    description,
    key_points: keyPoints,
    pitfalls,
    exercise,
    relation_to_topic: extra.relation_to_topic || `${name} 是理解 ${topic.value} 的重要节点。`,
    ...extra
  }
}

function fallbackFourierGraph(name = '傅里叶变换') {
  const nodes = [
    node('center', '傅里叶变换', 'center', '将时域信号转换到频域，分析信号包含哪些频率成分的方法。', ['正变换公式', '反变换公式', '频谱含义', '应用场景'], ['只背公式但不理解频域含义'], '求 x(t)=e^(-at)u(t), a>0 的傅里叶变换。', { relation_to_topic: '当前学习主题的核心概念' }),
    node('time_signal', '时域信号', 'basic', '用时间变量描述信号随时间变化的形式。', ['连续时间信号', '非周期信号', '单位阶跃'], ['忽略信号定义区间'], '画出一个指数衰减信号的时域图像。'),
    node('frequency_domain', '频域表示', 'core', '用频率成分描述信号结构，便于观察主频、带宽和相位变化。', ['频谱', '幅度谱', '相位谱'], ['把频域幅值误认为时域幅值'], '说明频谱峰值代表什么。'),
    node('forward_formula', '正变换公式', 'property', '把 x(t) 投影到复指数基函数上得到 X(jω)。', ['积分定义', '复指数', '收敛条件'], ['积分上下限和符号写错'], '写出傅里叶变换定义式。', { structure: 'X(jω)=∫_{-∞}^{∞}x(t)e^{-jωt}dt' }),
    node('inverse_formula', '反变换公式', 'property', '由频域表示恢复时域信号。', ['1/(2π)', '频域积分', '信号重构'], ['漏掉 1/(2π) 系数'], '写出傅里叶反变换公式。', { structure: 'x(t)=1/(2π)∫_{-∞}^{∞}X(jω)e^{jωt}dω' }),
    node('transform_pairs', '常用变换对', 'core', '常见信号与频域表达之间的对应表，是快速解题的基础。', ['δ(t)↔1', 'e^{-at}u(t)↔1/(a+jω)', 'cos 对应冲激'], ['机械套表但忽略参数范围'], '列出三个常用傅里叶变换对。'),
    node('linearity', '线性性质', 'core', '多个信号线性组合的变换等于各自变换的线性组合。', ['叠加', '比例系数', '分解求解'], ['忽略系数'], '用线性性质求两个信号和的频谱。'),
    node('time_shift', '时移性质', 'core', '时域延迟会在频域乘以相位因子，幅度谱不变。', ['e^{-jωt0}', '幅度不变', '相位线性变化'], ['正负号混淆'], 'x(t-t0) 的变换是什么？'),
    node('frequency_shift', '频移性质', 'core', '时域乘复指数会使频谱沿频率轴平移。', ['调制', '频谱搬移', '通信系统'], ['把时移和频移混淆'], '解释调制为什么会产生频谱搬移。'),
    node('convolution', '卷积性质', 'core', '时域卷积对应频域相乘，是滤波器分析的关键。', ['卷积', '频响', '滤波'], ['把卷积和乘法对应关系弄反'], '说明滤波器如何利用卷积性质。'),
    node('magnitude_spectrum', '幅度谱', 'core', '表示不同频率成分的强弱。', ['|X(jω)|', '主频', '带宽'], ['只看幅度忽略相位'], '给定频谱，指出主频位置。'),
    node('phase_spectrum', '相位谱', 'core', '表示各频率成分的相位信息，影响信号形状和时移。', ['∠X(jω)', '线性相位', '时延'], ['认为相位不重要'], '解释线性相位与时延的关系。'),
    node('filter_design', '滤波器设计', 'application', '通过频域特性选择保留或抑制某些频率成分。', ['低通', '高通', '带通'], ['不区分截止频率和采样频率'], '设计一个低通滤波思路。'),
    node('communication', '通信系统', 'application', '调制、解调和频谱搬移都依赖频域分析。', ['调制', '载波', '带宽'], ['忽略频谱重叠'], '解释 AM 调制的频谱变化。'),
    node('example', '典型例题', 'task', '通过 e^{-at}u(t) 的积分推导掌握公式使用。', ['写定义', '代入函数', '积分求解'], ['积分区间写成全实轴'], '求 e^{-at}u(t) 的傅里叶变换。'),
    node('assessment', '测评反馈', 'feedback', '根据公式题、性质题和实验题定位薄弱点。', ['错题归因', '专项复习', '路径调整'], ['只看分数不看错因'], '把错题归类到公式、性质或应用。')
  ]
  return {
    topic: name,
    nodes,
    edges: [
      { source: 'time_signal', target: 'center', relation: '前置知识', description: '时域信号是理解傅里叶变换输入对象的基础。' },
      { source: 'center', target: 'frequency_domain', relation: '转换', description: '傅里叶变换把时域描述转换为频域表示。' },
      { source: 'center', target: 'forward_formula', relation: '定义', description: '正变换公式定义了从 x(t) 到 X(jω) 的映射。' },
      { source: 'center', target: 'inverse_formula', relation: '恢复', description: '反变换公式用于从频域恢复时域信号。' },
      { source: 'center', target: 'transform_pairs', relation: '基础工具', description: '常用变换对能提升解题效率。' },
      { source: 'center', target: 'linearity', relation: '性质', description: '线性性质用于拆分复杂信号并组合结果。' },
      { source: 'center', target: 'time_shift', relation: '性质', description: '时移性质解释延迟对相位谱的影响。' },
      { source: 'center', target: 'frequency_shift', relation: '性质', description: '频移性质解释调制中的频谱搬移。' },
      { source: 'center', target: 'convolution', relation: '性质', description: '卷积性质连接时域系统响应和频域滤波分析。' },
      { source: 'frequency_domain', target: 'magnitude_spectrum', relation: '组成', description: '幅度谱描述频率成分强弱。' },
      { source: 'frequency_domain', target: 'phase_spectrum', relation: '组成', description: '相位谱描述频率成分的相位关系。' },
      { source: 'transform_pairs', target: 'example', relation: '用于求解', description: '典型例题通常从变换对或定义积分入手。' },
      { source: 'linearity', target: 'example', relation: '方法应用', description: '复杂信号可拆解后使用线性性质求解。' },
      { source: 'time_shift', target: 'magnitude_spectrum', relation: '幅度不变', description: '时移只改变相位，不改变幅度谱。' },
      { source: 'time_shift', target: 'phase_spectrum', relation: '相位变化', description: '时域延迟带来线性相位因子。' },
      { source: 'convolution', target: 'filter_design', relation: '应用', description: '滤波器设计依赖频域相乘关系。' },
      { source: 'frequency_domain', target: 'communication', relation: '应用', description: '通信系统中的调制和带宽分析需要频域表示。' },
      { source: 'example', target: 'assessment', relation: '检测掌握', description: '例题和小练习用于生成测评反馈。' },
      { source: 'frequency_shift', target: 'communication', relation: '应用场景', description: '频移性质解释调制中的频谱搬移。' },
      { source: 'forward_formula', target: 'transform_pairs', relation: '性质推导', description: '常用变换对可以由定义式推导得到。' }
    ],
    summary: `${name} 图谱围绕时域到频域的转换主线，连接公式、性质、频谱解释、应用场景和测评反馈。`,
    learning_suggestions: ['先理解时域与频域的对应关系', '再掌握公式与常用变换对', '最后通过例题和 FFT 实验完成迁移']
  }
}

function fallbackCombinationalGraph(name = '组合逻辑电路') {
  const nodes = [
    node('center', '组合逻辑电路', 'center', '组合逻辑电路的输出只由当前输入变量决定，不依赖历史状态，重点是用真值表、逻辑函数和器件实现描述输入到输出的映射关系。', ['无记忆特性', '输入变量', '输出函数', '器件实现'], ['混淆组合逻辑与时序逻辑', '忽略低有效输出'], '判断一个电路是否属于组合逻辑电路，并说明理由。', { relation_to_topic: '当前中心主题' }),
    node('logic_gate', '逻辑门', 'basic', '逻辑门是组合逻辑电路的基本组成单元，包括与门、或门、非门、与非门、或非门和异或门。', ['与门', '或门', '非门', '异或门'], ['把门电路符号和逻辑功能混淆'], '写出与门、或门、非门的真值表。'),
    node('boolean_algebra', '布尔代数', 'basic', '布尔代数用于描述和化简逻辑变量之间的关系，是逻辑函数推导和化简的数学工具。', ['交换律', '结合律', '吸收律', '德摩根定律'], ['直接套公式但不检查变量取反'], '用德摩根定律化简一个逻辑表达式。'),
    node('truth_table', '真值表', 'basic', '真值表枚举所有输入组合及对应输出，是从问题需求推导逻辑函数的基础。', ['输入组合', '输出结果', '二进制顺序'], ['漏填输入组合', '变量顺序写反'], '为 3 个输入变量列出完整真值表。'),
    node('logic_function', '逻辑函数', 'core', '逻辑函数用布尔表达式描述输入变量和输出之间的映射关系，可由真值表、最小项或最大项表达。', ['与或非表达式', '最小项', '最大项'], ['最小项编号和输入变量顺序对应错'], '根据真值表写出 F(A,B,C) 的最小项表达式。'),
    node('kmap', '卡诺图化简', 'property', '卡诺图化简通过合并相邻最小项得到更简洁的与或表达式。圈组数量必须是 2 的幂，并且应尽量圈大、圈少。', ['最小项填图', '边界相邻', '圈组化简'], ['忽略边界相邻', '圈组数量不是 2 的幂'], '将 F(A,B,C)=Σm(1,3,5,7) 用卡诺图化简。'),
    node('decoder', '译码器', 'core', '译码器把二进制编码输入转换为多个互斥输出，常用于地址译码和数码管显示。', ['二进制输入', '互斥输出', '使能控制'], ['忽略使能端和输出有效电平'], '解释 3-8 译码器的输入输出关系。'),
    node('mux', '数据选择器', 'core', '数据选择器根据选择端从多路输入中选出一路输出，可用于实现逻辑函数和数据通道选择。', ['选择端', '数据输入', '输出通道'], ['选择端编号和数据端对应错误'], '用 4 选 1 数据选择器实现一个 2 变量逻辑函数。'),
    node('half_adder', '半加器', 'core', '半加器完成两个 1 位二进制数相加，输出和位与进位位。', ['S=A⊕B', 'C=AB'], ['把和位与进位位公式写反'], '写出半加器的真值表。'),
    node('full_adder', '全加器', 'core', '全加器在半加器基础上加入低位进位输入，可级联构成多位加法器。', ['进位输入', '和位', '进位输出'], ['忽略低位进位 Cin'], '推导一位全加器的和位和进位输出表达式。'),
    node('ls138', '74LS138 译码器', 'application', '74LS138 是 3 线-8 线译码器，输入 A/B/C 三位编码，输出 Y0-Y7 八个互斥低有效信号，常用于地址译码和逻辑函数实现。', ['A/B/C 输入', 'Y0-Y7 输出', '使能端', '低有效输出'], ['忘记输出低有效', '使能端接法错误'], '用 74LS138 实现 F(A,B,C)=Σm(1,3,5)。'),
    node('hazard', '竞争冒险', 'mistake', '竞争冒险是由于不同信号路径延迟不同导致输出出现短暂毛刺的现象，可通过冗余项或仿真检查。', ['传播延迟', '毛刺', '冗余项'], ['只看稳态真值表而忽略瞬态毛刺'], '给出一个可能产生竞争冒险的组合逻辑例子。')
  ]
  return {
    topic: name,
    nodes,
    edges: [
      { source: 'logic_gate', target: 'center', relation: '基础组成', description: '逻辑门是组合逻辑电路的基本硬件单元。' },
      { source: 'boolean_algebra', target: 'logic_function', relation: '表达工具', description: '布尔代数用于表达和化简逻辑函数。' },
      { source: 'truth_table', target: 'logic_function', relation: '推导', description: '真值表可推导出输出逻辑函数。' },
      { source: 'logic_function', target: 'kmap', relation: '化简', description: '逻辑函数可通过卡诺图进行化简。' },
      { source: 'center', target: 'decoder', relation: '典型结构', description: '译码器是组合逻辑电路的重要结构。' },
      { source: 'center', target: 'mux', relation: '典型结构', description: '数据选择器常用于数据通道选择和逻辑函数实现。' },
      { source: 'center', target: 'half_adder', relation: '典型结构', description: '半加器是组合逻辑中的基本运算结构。' },
      { source: 'half_adder', target: 'full_adder', relation: '扩展', description: '全加器在半加器基础上加入低位进位。' },
      { source: 'decoder', target: 'ls138', relation: '典型器件', description: '74LS138 是译码器的典型芯片。' },
      { source: 'hazard', target: 'center', relation: '易错点', description: '竞争冒险是组合逻辑设计中需要检查的动态问题。' }
    ],
    summary: '组合逻辑电路图谱围绕逻辑门、真值表、逻辑函数、卡诺图化简、典型器件和应用场景组织。',
    learning_suggestions: ['先掌握真值表和逻辑函数，再练习卡诺图化简。', '学习 74LS138、74LS151 等典型器件时重点关注使能端和有效电平。']
  }
}

function fallbackGenericGraph(name = topic.value) {
  const nodes = [
    node('center', name, 'center', `${name} 是本次学习的中心主题，需要从概念、方法、练习和应用四个层次建立理解。`, ['基础概念', '核心原理', '典型例题'], ['只记结论不理解条件'], `用三句话解释${name}的核心思想。`, { relation_to_topic: '当前学习主题' }),
    node('basic-1', '前置知识', 'basic', `学习 ${name} 前需要补齐的基础概念。`, ['概念定义', '符号含义', '适用条件'], ['忽略基础定义'], '列出两个前置概念。'),
    node('core-1', '核心方法', 'core', `${name} 的关键方法和基本步骤。`, ['步骤拆解', '条件判断', '例题迁移'], ['步骤顺序混乱'], '完成一道典型例题。'),
    node('property-1', '关键结构', 'property', `${name} 中常见的公式、结构或流程。`, ['结构表达', '变量含义', '推导逻辑'], ['公式和含义脱节'], '写出关键公式或流程。'),
    node('mistake-1', '常见错误', 'mistake', `学生学习 ${name} 时常见的理解偏差。`, ['概念混淆', '条件遗漏', '步骤跳跃'], ['只看答案不复盘'], '指出一个易错点并解释原因。'),
    node('application-1', '应用场景', 'application', `${name} 在课程作业、实验或项目中的应用。`, ['课程作业', '实验报告', '项目实践'], ['不会迁移到新情境'], '举出一个应用场景。'),
    node('task-1', '练习任务', 'task', `用于检测 ${name} 掌握程度的练习。`, ['选择题', '简答题', '实践题'], ['不做错题归因'], `完成一道 ${name} 应用题。`),
    node('feedback-1', '测评反馈', 'feedback', `根据 ${name} 的测评结果调整路径和复习计划。`, ['薄弱点定位', '路径调整', '间隔复习'], ['只看分数'], '把错题归因到具体知识点。')
  ]
  return {
    topic: name,
    nodes,
    edges: [
      { source: 'basic-1', target: 'center', relation: '前置知识', description: '前置知识帮助理解中心主题。' },
      { source: 'center', target: 'core-1', relation: '包含关系', description: '核心方法构成主题学习主线。' },
      { source: 'core-1', target: 'property-1', relation: '性质推导', description: '关键结构支撑方法推导。' },
      { source: 'property-1', target: 'task-1', relation: '练习任务', description: '练习用于验证公式或流程掌握程度。' },
      { source: 'core-1', target: 'application-1', relation: '应用场景', description: '核心方法可迁移到应用任务。' },
      { source: 'mistake-1', target: 'feedback-1', relation: '易错点', description: '易错点需要进入测评反馈和复习计划。' },
      { source: 'task-1', target: 'feedback-1', relation: '测评反馈', description: '练习结果用于动态调整学习路径。' }
    ],
    summary: `围绕 ${name} 生成的离线演示图谱，覆盖前置知识、核心方法、关键结构、应用场景和反馈闭环。`,
    learning_suggestions: [`先补齐 ${name} 的前置知识`, '再通过例题和练习验证掌握度', '最后结合测评结果调整复习计划']
  }
}

function fallbackGraph(name = topic.value) {
  if (String(name).includes('傅里叶')) return fallbackFourierGraph(name)
  if (String(name).includes('组合逻辑')) return fallbackCombinationalGraph(name)
  return fallbackGenericGraph(name)
}

function normalizeGraph(data) {
  const hasNodes = data && Array.isArray(data.nodes) && data.nodes.length
  const graphTopic = data?.topic
  const topicMismatch = hasNodes && graphTopic && topic.value &&
    graphTopic !== topic.value &&
    !String(graphTopic).includes(topic.value) &&
    !String(topic.value).includes(graphTopic)
  const candidate = hasNodes && !topicMismatch ? data : fallbackGraph(topic.value)
  const genericNames = new Set(['关键方法', '核心原理', '基础概念', '实践应用', '完成概念图', '做专项练习', '复习测评', '课程作业', '实验报告', '项目实践', '再掌握核心方法', '先理解问题场景', '用测评结果反向调整路径'])
  const preparedNodes = candidate.nodes.map(item => ({ ...item, type: normalizeNodeType(item.type) }))
  const cleanedNodes = preparedNodes.filter(item => item.id === 'center' || !genericNames.has(item.name))
  const nodeIds = new Set(cleanedNodes.map(item => item.id))
  const rawEdges = candidate.edges || candidate.links || []
  const edges = rawEdges.filter(edge => nodeIds.has(edge.source) && nodeIds.has(edge.target))
  if (!edges.length) return fallbackGraph(candidate.topic || topic.value)
  return {
    ...candidate,
    nodes: cleanedNodes.map(item => ({
      key_points: [],
      pitfalls: [],
      ...item,
      type: normalizeNodeType(item.type),
      category: item.category || typeLabel(normalizeNodeType(item.type))
    })),
    edges
  }
}

const graphOption = computed(() => {
  renderNonce.value
  const categoryMap = Object.fromEntries(filterOptions.map((item, index) => [item.type, index]))
  const colorMap = Object.fromEntries(filterOptions.map(item => [item.type, item.color]))
  const visibleSource = (graph.value.nodes || []).filter(item => {
    if (focusNodeIds.value) return focusNodeIds.value.has(item.id)
    return item.type === 'center' || activeTypes.value.includes(item.type)
  })
  const totals = visibleSource.reduce((acc, item) => {
    acc[item.type] = (acc[item.type] || 0) + 1
    return acc
  }, {})
  const seen = {}
  const nodes = (graph.value.nodes || [])
    .filter(item => {
      if (focusNodeIds.value) return focusNodeIds.value.has(item.id)
      return item.type === 'center' || activeTypes.value.includes(item.type)
    })
    .map(item => ({
      ...item,
      ...nodePosition(item, seen[item.type] = (seen[item.type] || 0) + 1, totals[item.type] || 1),
      graph_id: item.id,
      name: item.id,
      label_name: item.name,
      category_label: item.category || typeLabel(item.type),
      category: categoryMap[item.type] ?? 0,
      symbol: item.type === 'property' ? 'roundRect' : 'circle',
      symbolSize: item.type === 'center' ? 82 : item.type === 'core' ? 56 : item.type === 'property' ? 54 : 48,
      itemStyle: {
        color: colorMap[item.type] || '#A8B3C5',
        borderColor: '#ffffff',
        borderWidth: item.type === 'center' ? 3 : 2,
        shadowBlur: item.type === 'center' ? 20 : 8,
        shadowColor: 'rgba(79, 107, 237, .18)'
      }
    }))
  const nodeIdSet = new Set(nodes.map(item => item.graph_id))
  const rawChartLinks = (graph.value.edges || []).map(edge => ({
      source: edge.source,
      target: edge.target,
      value: edge.relation,
      relation: edge.relation,
      description: edge.description,
      source_id: edge.source,
      target_id: edge.target,
      lineStyle: { color: '#A7B4C7', width: 1.8, opacity: 0.95, curveness: 0.12 },
      label: {
        show: showRelationLabels.value,
        formatter: edge.relation || '',
        color: '#64748B',
        fontSize: 10
      }
    }))
  const links = rawChartLinks.filter(link => nodeIdSet.has(link.source) && nodeIdSet.has(link.target))
  const invalidLinks = rawChartLinks.filter(link => !nodeIdSet.has(link.source) || !nodeIdSet.has(link.target))
  if (invalidLinks.length) console.warn('[KG] invalid links filtered', invalidLinks)
  return {
    backgroundColor: 'transparent',
    tooltip: {
      confine: true,
      formatter: params => params.dataType === 'edge'
        ? `<b>${params.data.relation}</b><br/>${params.data.description || ''}`
        : `<b>${params.data.label_name || params.data.name}</b><br/>${params.data.description || ''}`
    },
    animationDurationUpdate: 450,
    series: [{
      type: 'graph',
      layout: 'force',
      roam: true,
      draggable: true,
      top: 34,
      right: 38,
      bottom: 34,
      left: 38,
      categories: filterOptions.map(item => ({ name: item.label })),
      data: nodes,
      links,
      edgeSymbol: ['none', 'arrow'],
      edgeSymbolSize: [0, 8],
      label: {
        show: true,
        position: 'right',
        distance: 8,
        formatter: params => params.data.label_name || params.data.name,
        color: '#1F2937',
        fontSize: 12,
        fontWeight: 700,
        overflow: 'break',
        width: 86,
        lineHeight: 15
      },
      edgeLabel: {
        show: showRelationLabels.value,
        formatter: params => params.data.relation || '',
        color: '#64748B',
        fontSize: 10,
        backgroundColor: 'rgba(255,255,255,.72)',
        borderRadius: 4,
        padding: [2, 4]
      },
      labelLayout: { hideOverlap: true },
      force: { repulsion: 540, edgeLength: [110, 210], gravity: 0.04, friction: 0.22 },
      lineStyle: { color: '#A7B4C7', width: 1.8, opacity: 0.95, curveness: 0.12 },
      emphasis: {
        focus: 'adjacency',
        blurScope: 'coordinateSystem',
        label: { show: true, fontSize: 14, fontWeight: 800 },
        lineStyle: { width: 3, opacity: 1, color: '#5B7CFA' }
      },
      blur: {
        itemStyle: { opacity: 0.28 },
        lineStyle: { opacity: 0.12 },
        label: { opacity: 0.35 }
      }
    }]
  }
})

function nodePosition(item, index, total) {
  if (item.type === 'center') return { x: 0, y: 0, fixed: false }
  const sectors = {
    basic: { angle: Math.PI, radius: 270, spread: 0.46 },
    core: { angle: -Math.PI / 2, radius: 245, spread: 0.72 },
    property: { angle: -Math.PI / 5, radius: 275, spread: 0.45 },
    mistake: { angle: 0.12, radius: 285, spread: 0.32 },
    application: { angle: Math.PI / 3.2, radius: 285, spread: 0.45 },
    task: { angle: Math.PI / 2, radius: 270, spread: 0.42 },
    feedback: { angle: Math.PI * 0.78, radius: 275, spread: 0.30 },
  }
  const sector = sectors[item.type] || { angle: Math.PI / 2, radius: 250, spread: 0.4 }
  const offset = total > 1 ? (index - 1) / (total - 1) - 0.5 : 0
  const angle = sector.angle + offset * sector.spread
  const ringOffset = (index % 2 ? 1 : -1) * Math.min(26, total * 4)
  const radius = sector.radius + ringOffset
  return {
    x: Math.round(Math.cos(angle) * radius),
    y: Math.round(Math.sin(angle) * radius),
    fixed: false
  }
}

function nodeFormula(item) {
  if (!item) return ''
  if (item.structure) return item.structure
  if ((item.name || '').includes('傅里叶变换')) {
    return 'X(jω)=∫x(t)e^(-jωt)dt；x(t)=1/(2π)∫X(jω)e^(jωt)dω'
  }
  if ((item.name || '').includes('变换对')) {
    return 'δ(t)↔1；1↔2πδ(ω)；e^(-at)u(t)↔1/(a+jω)；rect(t/T)↔TSa(ωT/2)；cos(ω0t)↔π[δ(ω-ω0)+δ(ω+ω0)]'
  }
  if ((item.name || '').includes('时移')) {
    return 'x(t-t0) ↔ X(jω)e^{-jωt0}。时域延迟不会改变幅度谱，但会引入线性相位变化。'
  }
  if (item.type === 'property') return (item.key_points || []).join('；')
  return '该节点更偏概念或关系型知识，重点是理解条件、作用和应用边界。'
}

function toggleType(type) {
  if (type === 'center') return
  focusNodeIds.value = null
  activeTypes.value = activeTypes.value.includes(type)
    ? activeTypes.value.filter(item => item !== type)
    : [...activeTypes.value, type]
  refreshChart()
}

function selectNode(params) {
  if (params.dataType === 'node') selectedNode.value = params.data
  if (params.dataType === 'edge') {
    notice.value = `关系：${params.data.relation || params.data.value || ''}。${params.data.description || ''}`
  }
}

function clearSelection() {
  selectedNode.value = null
  notice.value = '已取消节点选中，可拖拽或缩放继续查看图谱。'
}

function focusNode(params) {
  if (params.dataType !== 'node') return
  const selectedId = params.data.graph_id || params.data.id
  if (!selectedId) return
  const ids = new Set(['center', selectedId])
  for (const edge of graph.value.edges || []) {
    if (edge.source === selectedId) ids.add(edge.target)
    if (edge.target === selectedId) ids.add(edge.source)
  }
  focusNodeIds.value = ids
  selectedNode.value = params.data
  notice.value = `已聚焦“${params.data.label_name || params.data.name}”及其一阶关联节点。`
  refreshChart()
}

function toggleRelationLabels() {
  showRelationLabels.value = !showRelationLabels.value
  refreshChart()
}

function showCoreOnly() {
  focusNodeIds.value = null
  activeTypes.value = ['center', 'core', 'property']
  notice.value = '已切换为核心知识视图。'
  refreshChart()
}

function showAllTypes() {
  focusNodeIds.value = null
  activeTypes.value = filterOptions.map(item => item.type)
  notice.value = '已显示全部节点类型。'
  refreshChart()
}

function fitCanvas() {
  focusNodeIds.value = null
  renderNonce.value += 1
  nextTick(() => chartRef.value?.resizeChart?.())
  notice.value = '已适应画布并刷新图谱视图。'
}

function handleChartError(error) {
  chartError.value = error?.message || String(error || '未知渲染错误')
  console.error('[KnowledgeGraph] render error', error)
}

async function refreshChart() {
  await nextTick()
  renderNonce.value += 1
  await nextTick()
  chartRef.value?.resizeChart?.()
}

async function restoreGraph() {
  chartError.value = ''
  try {
    await learningStore.hydrateRemote(api)
  } catch (err) {
    console.warn('[KnowledgeGraph] hydrate skipped', err)
  }
  topic.value = storeState.topic || topic.value
  const rawCached = storeState.knowledgeGraph || {}
  let cached = normalizeGraph(rawCached)
  if (!Array.isArray(rawCached.nodes) || !rawCached.nodes.length) {
    try {
      const remote = await api.currentKnowledgeGraph()
      cached = normalizeGraph(remote)
      learningStore.setKnowledgeGraph(cached, cached.topic || topic.value)
    } catch (err) {
      console.warn('[KnowledgeGraph] current graph fallback', err)
      cached = normalizeGraph(fallbackGraph(topic.value))
      learningStore.setKnowledgeGraph(cached, cached.topic || topic.value)
    }
  }
  graph.value = cached
  selectedNode.value = (graph.value.nodes || []).find(item => item.id === 'center') || graph.value.nodes?.[0] || null
  await refreshChart()
}

function resetView() {
  focusNodeIds.value = null
  activeTypes.value = filterOptions.map(item => item.type)
  selectedNode.value = (graph.value.nodes || [])[0] || null
  notice.value = '图谱视图已重置。'
  refreshChart()
}

async function generate() {
  if (loading.value) return
  loading.value = true
  error.value = ''
  notice.value = '正在生成知识图谱...'
  chartError.value = ''
  focusNodeIds.value = null
  selectedNode.value = null
  console.log('[KnowledgeGraph] generate clicked', topic.value)
  try {
    learningStore.setTopic(topic.value)
    let res
    try {
      res = await api.generateKnowledgeGraphStream(
        { user_id: 'demo-student', topic: topic.value, profile: storeState.profile },
        {
          onStatus: (message) => { if (message) notice.value = message },
          onPreview: (message) => { if (message) notice.value = message },
          onProgress: (value, data) => {
            const message = data?.message || notice.value || '正在生成知识图谱...'
            notice.value = `${message} ${Math.round(Number(value) || 0)}%`
          }
        }
      )
    } catch (streamError) {
      res = await api.generateKnowledgeGraph({ user_id: 'demo-student', topic: topic.value, profile: storeState.profile })
    }
    console.log('[KnowledgeGraph] api response', res)
    console.log('[KG] raw response', res)
    console.log('[KG] raw nodes', res.nodes?.length)
    console.log('[KG] raw edges', res.edges?.length)
    graph.value = normalizeGraph(res)
    selectedNode.value = graph.value.nodes?.[0] || null
    learningStore.setKnowledgeGraph(graph.value, graph.value.topic)
    const award = learningStore.awardPoints('graph_generate', graph.value.topic, 20, { category: 'generate' })
    await learningStore.saveRemote(api)
    notice.value = award.awarded
      ? `知识图谱已生成，可缩放、拖拽并点击节点查看详情。${award.message}`
      : '知识图谱已生成，本次不重复增加积分。'
  } catch (err) {
    console.error('[KnowledgeGraph] generate error', err)
    graph.value = normalizeGraph(fallbackGraph(topic.value))
    selectedNode.value = graph.value.nodes[0]
    learningStore.setKnowledgeGraph(graph.value, graph.value.topic)
    await learningStore.saveRemote(api)
    error.value = `${err.message || '知识图谱接口暂不可用'}。已切换到离线演示图谱。`
  } finally {
    loading.value = false
    await refreshChart()
  }
}

function triggerDownload(filename) {
  const link = document.createElement('a')
  link.href = api.downloadUrl(filename)
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
}

async function exportGraph() {
  if (exporting.value) return
  exporting.value = true
  error.value = ''
  try {
    const title = `${graph.value.topic || topic.value}知识图谱`
    const res = await api.exportMarkdown(`${graph.value.topic || topic.value}知识图谱`, {
      topic: graph.value.topic || topic.value,
      knowledge_graph: graph.value,
      summary: graph.value.summary,
      resource_package: storeState.resourcePackage
    })
    const result = await api.downloadExportResult(res, `${title}.md`)
    notice.value = result.message || '知识图谱已导出。'
  } catch (err) {
    error.value = err.message || '图谱导出失败'
  } finally {
    exporting.value = false
  }
}

onMounted(async () => {
  await restoreGraph()
})

onActivated(async () => {
  await restoreGraph()
})

watch(() => storeState.knowledgeGraph, async (value) => {
  if (!value?.nodes?.length) return
  graph.value = normalizeGraph(value)
  selectedNode.value = (graph.value.nodes || []).find(item => item.id === selectedNode.value?.id) || graph.value.nodes?.[0] || null
  await refreshChart()
}, { deep: false })
</script>

<template>
  <div class="chart-wrap">
    <div v-if="loading" class="chart-skeleton">图表加载中...</div>
    <div ref="chartEl" class="chart" :style="chartStyle"></div>
  </div>
</template>

<script setup>
import { computed, nextTick, onActivated, onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = defineProps({
  option: { type: Object, required: true },
  debugName: { type: String, default: '' },
  height: { type: String, default: '' },
  clearBeforeSetOption: { type: Boolean, default: true }
})
const emit = defineEmits(['chart-click', 'chart-dblclick', 'chart-blank-click', 'render-error', 'chart-ready'])
const chartEl = ref(null)
const loading = ref(true)
let echarts
let chart
let disposed = false

const chartStyle = computed(() => props.height ? { height: props.height, minHeight: props.height } : {})

function debug(...args) {
  if (props.debugName) console.log(`[${props.debugName}]`, ...args)
}

async function ensureChart() {
  if (disposed || chart) return chart
  try {
    if (!echarts) echarts = await import('echarts')
    await nextTick()
    if (!disposed && chartEl.value) {
      const rect = chartEl.value.getBoundingClientRect()
      debug('init chart', chartEl.value, { width: rect.width, height: rect.height })
      if (rect.width < 10 || rect.height < 10) {
        emit('render-error', new Error(`图表容器尺寸异常：${Math.round(rect.width)}x${Math.round(rect.height)}`))
      }
      chart = echarts.init(chartEl.value, null, { renderer: 'canvas' })
      chart.on('click', (params) => emit('chart-click', params))
      chart.on('dblclick', (params) => emit('chart-dblclick', params))
      chart.getZr().on('click', (event) => {
        if (!event.target) emit('chart-blank-click')
      })
      emit('chart-ready', chart)
      loading.value = false
    }
  } catch (error) {
    loading.value = false
    emit('render-error', error)
  }
  return chart
}

async function render() {
  try {
    const instance = await ensureChart()
    if (instance && props.option) {
      await nextTick()
      instance.dispatchAction?.({ type: 'hideTip' })
      if (props.clearBeforeSetOption) instance.clear()
      instance.setOption(props.option, { notMerge: true, lazyUpdate: false })
      debug('setOption done')
      if (!disposed) instance.resize()
      requestAnimationFrame(() => { if (!disposed) instance?.resize() })
      window.setTimeout(() => { if (!disposed) instance?.resize() }, 120)
      window.setTimeout(() => { if (!disposed) instance?.resize() }, 360)
    }
  } catch (error) {
    emit('render-error', error)
  }
}

function resize() {
  chart?.resize()
}

function resizeChart() {
  chart?.resize()
}

function clearChart() {
  chart?.dispatchAction?.({ type: 'hideTip' })
  chart?.clear()
}

onMounted(() => {
  render()
  window.addEventListener('resize', resize, { passive: true })
})

watch(() => props.option, render, { deep: false })

onActivated(() => {
  requestAnimationFrame(() => {
    if (!disposed) chart?.resize()
  })
})

onBeforeUnmount(() => {
  disposed = true
  window.removeEventListener('resize', resize)
  chart?.dispatchAction?.({ type: 'hideTip' })
  chart?.off?.('click')
  chart?.off?.('dblclick')
  chart?.dispose()
  chart = null
})

defineExpose({ resizeChart, clearChart })
</script>

<style scoped>
.chart-wrap {
  position: relative;
  min-height: 320px;
  width: 100%;
}

.chart {
  width: 100%;
  min-height: 320px;
}

.chart-skeleton {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  border-radius: 16px;
  color: #475569;
  background: linear-gradient(90deg, #f1f5f9, #ffffff, #eef4ff);
  background-size: 200% 100%;
  animation: chart-loading 1.2s ease-in-out infinite;
  z-index: 2;
}

@keyframes chart-loading {
  50% { background-position: 100% 0; }
}
</style>

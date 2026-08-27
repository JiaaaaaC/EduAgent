<template>
  <div class="agent-flow">
    <div v-for="agent in agents" :key="agent.key || agent.name" class="agent-step" :class="statusClass(agent.status)">
      <div class="agent-icon">{{ label(agent.status) }}</div>
      <div>
        <strong>{{ agent.name }}</strong>
        <span>{{ agent.role }}</span>
        <p>{{ agent.message || '等待调度' }}</p>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({ agents: { type: Array, default: () => [] } })
const statusClass = (status = '') => {
  const value = String(status || '').toLowerCase()
  if (value.includes('review') || value.includes('审核')) return 'review'
  if (value.includes('done') || value.includes('success') || value.includes('完成') || value.includes('通过')) return 'done'
  if (value.includes('running') || value.includes('loading') || value.includes('生成') || value.includes('运行')) return 'running'
  if (value.includes('fail') || value.includes('error') || value.includes('失败')) return 'failed'
  return 'wait'
}
const label = (status = '') => {
  const value = String(status || '').toLowerCase()
  if (value.includes('review')) return '✓'
  if (value.includes('done') || value.includes('success') || value.includes('完成') || value.includes('通过')) return '✓'
  if (value.includes('running') || value.includes('loading') || value.includes('生成') || value.includes('运行')) return '…'
  if (value.includes('fail') || value.includes('error') || value.includes('失败')) return '!'
  return '•'
}
</script>


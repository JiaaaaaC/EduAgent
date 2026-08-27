<template>
  <div class="state-card error-state-card">
    <span class="badge amber">安全显示模式</span>
    <strong>{{ title }}</strong>
    <p class="muted">{{ description }}</p>
    <p v-if="message" class="risk">{{ message }}</p>
    <div class="button-row">
      <button class="btn secondary-action-button" @click="$emit('home')">返回工作台</button>
      <button class="btn primary-action-button" @click="$emit('retry')">重新加载当前页</button>
    </div>
  </div>
</template>

<script setup>
defineProps({
  title: { type: String, default: '页面加载失败' },
  description: { type: String, default: '当前页面组件渲染异常，系统已切换为安全显示模式。' },
  message: { type: String, default: '' }
})
defineEmits(['home', 'retry'])
</script>

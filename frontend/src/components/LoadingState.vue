<template>
  <div class="state-card loading-state">
    <div class="state-spinner"></div>
    <div>
      <strong>{{ title }}</strong>
      <p class="muted">{{ description }}</p>
    </div>
  </div>
</template>

<script setup>
defineProps({
  title: { type: String, default: '页面加载中' },
  description: { type: String, default: '正在准备演示数据和页面组件，请稍候。' }
})
</script>

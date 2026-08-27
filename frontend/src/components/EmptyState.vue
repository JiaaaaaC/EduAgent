<template>
  <div class="state-card empty-state-card">
    <strong>{{ title }}</strong>
    <p class="muted">{{ description }}</p>
    <button v-if="actionText" class="btn secondary-action-button" @click="$emit('action')">{{ actionText }}</button>
  </div>
</template>

<script setup>
defineProps({
  title: { type: String, default: '暂无数据' },
  description: { type: String, default: '请先完成学习画像，或加载演示数据继续体验。' },
  actionText: { type: String, default: '' }
})
defineEmits(['action'])
</script>

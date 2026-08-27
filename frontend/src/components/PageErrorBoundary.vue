<template>
  <ErrorState
    v-if="error"
    :message="errorMessage"
    @home="goHome"
    @retry="retry"
  />
  <slot v-else :key="retryKey"></slot>
</template>

<script setup>
import { computed, onErrorCaptured, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ErrorState from './ErrorState.vue'

const route = useRoute()
const router = useRouter()
const error = ref(null)
const retryKey = ref(0)
const errorMessage = computed(() => error.value?.message || String(error.value || '未知错误'))

onErrorCaptured((err) => {
  console.error('[PageErrorBoundary] page render error', err)
  error.value = err
  return false
})

watch(() => route.fullPath, () => {
  error.value = null
  retryKey.value += 1
})

function retry() {
  error.value = null
  retryKey.value += 1
}

function goHome() {
  error.value = null
  router.push('/')
}
</script>

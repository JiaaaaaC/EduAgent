<template>
  <ErrorState
    title="页面加载失败"
    description="当前路由组件加载异常，系统已切换为安全显示模式。"
    :message="message"
    @home="router.push('/')"
    @retry="reload"
  />
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import ErrorState from './ErrorState.vue'

const props = defineProps({
  error: { type: [Error, Object, String], default: null }
})
const router = useRouter()
const message = computed(() => props.error?.message || String(props.error || '组件加载失败'))

function reload() {
  window.location.reload()
}
</script>

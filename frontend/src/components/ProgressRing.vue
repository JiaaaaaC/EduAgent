<template>
  <div class="ring" :style="style">
    <div>
      <strong>{{ Math.round(value * 100) }}</strong>
      <span>%</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
const props = defineProps({ value: { type: Number, default: 0 } })
const style = computed(() => ({
  background: `conic-gradient(#2563eb ${Math.round(props.value * 100)}%, #e5eaf5 0)`
}))
</script>

<style scoped>
.ring {
  width: 126px;
  height: 126px;
  border-radius: 50%;
  display: grid;
  place-items: center;
}
.ring > div {
  width: 92px;
  height: 92px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: #fff;
  box-shadow: inset 0 0 0 1px rgba(37, 99, 235, .12);
}
.ring strong { font-size: 30px; line-height: 1; }
.ring span { color: #667085; margin-top: -16px; }
</style>


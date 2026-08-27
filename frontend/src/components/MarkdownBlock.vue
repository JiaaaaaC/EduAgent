<template>
  <div class="markdown-body" ref="root" v-html="html"></div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import MarkdownIt from 'markdown-it'

const props = defineProps({ content: { type: [String, Object, Array], default: '' } })
const root = ref(null)
const md = new MarkdownIt({ html: true, linkify: true, breaks: true })
let mermaid
let disposed = false

const source = computed(() => {
  if (typeof props.content === 'string') return props.content
  try {
    return '```json\n' + JSON.stringify(props.content ?? {}, null, 2) + '\n```'
  } catch {
    return '```text\n内容暂时无法序列化，已进入安全显示模式。\n```'
  }
})
const html = computed(() => {
  try {
    return md.render(source.value).replace(/<code class="language-mermaid">([\s\S]*?)<\/code>/g, '<div class="mermaid">$1</div>')
  } catch (error) {
    console.warn('Markdown render failed', error)
    return '<p class="muted">内容渲染失败，已切换为安全显示模式。</p>'
  }
})

watch(html, async () => {
  await nextTick()
  if (!disposed && root.value) {
    const nodes = root.value.querySelectorAll('.mermaid')
    if (!nodes.length) return
    nodes.forEach((node, index) => {
      node.removeAttribute('data-processed')
      node.id = `mermaid-${Date.now()}-${index}`
    })
    try {
      if (!mermaid) {
        const module = await import('mermaid')
        mermaid = module.default
        mermaid.initialize({ startOnLoad: false, theme: 'base', securityLevel: 'loose' })
      }
      await mermaid.run({ nodes })
    } catch (err) {
      console.warn('Mermaid render failed', err)
    }
  }
}, { immediate: true })

onBeforeUnmount(() => {
  disposed = true
})
</script>

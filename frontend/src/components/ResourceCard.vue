<template>
  <article class="resource-card">
    <div class="card-head">
      <div>
        <span class="tag">{{ resource.type }}</span>
        <h3>{{ resource.title }}</h3>
      </div>
      <button class="icon-btn" @click="$emit('export', resource, 'markdown')" title="导出 Markdown">
        <Download size="18" />
      </button>
    </div>
    <p class="muted">{{ resource.summary }}</p>
    <div class="meta-grid">
      <span>难度：{{ resource.difficulty }}</span>
      <span>预计：{{ resource.estimated_time }}</span>
      <span>可信度：{{ Math.round((resource.confidence || 0) * 100) }}%</span>
      <span>审核：{{ resource.review_status }}</span>
    </div>
    <div v-if="resource.quality_review" class="review-box">
      <div class="button-row" style="justify-content:space-between">
        <strong>{{ resource.quality_review.agent || 'ReviewAgent' }}</strong>
        <span class="badge green">{{ resource.quality_review.status || resource.review_status }}</span>
      </div>
      <p class="muted">{{ (resource.quality_review.suggestions || [])[0] || '已完成主题一致性、来源依据和画像匹配检查。' }}</p>
    </div>
    <div v-if="resource.risk_note" class="risk">{{ resource.risk_note }}</div>
    <div class="content-preview">
      <MarkdownBlock :content="resource.content" />
    </div>
    <div class="sources">
      <strong>依据来源</strong>
      <span v-for="source in resource.sources" :key="source">{{ source }}</span>
    </div>
    <div class="button-row">
      <button class="btn ghost" @click="$emit('detail', resource)">查看详情</button>
      <div class="export-group">
        <button class="export-btn export-button" @click="$emit('export', resource, 'markdown')">导出 MD</button>
        <button class="export-btn export-button" @click="$emit('export', resource, 'pptx')">导出 PPTX</button>
        <button class="export-btn export-button" @click="$emit('export', resource, 'pdf')">导出 PDF</button>
      </div>
    </div>
  </article>
</template>

<script setup>
import { Download } from 'lucide-vue-next'
import MarkdownBlock from './MarkdownBlock.vue'
defineProps({ resource: { type: Object, required: true } })
defineEmits(['export', 'detail'])
</script>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { marked } from 'marked'
import { ElImageViewer } from 'element-plus'

const props = defineProps({
  title: { type: String, default: '' },
  contentHtml: { type: String, default: '' },
  contentMarkdown: { type: String, default: '' },
  breadcrumb: { type: Array, default: () => [] },
  prevSection: { type: Object, default: null },
  nextSection: { type: Object, default: null },
})

const emit = defineEmits(['navigate'])

const bodyRef = ref(null)
const headings = ref([])
const viewerVisible = ref(false)
const viewerSrc = ref('')

const renderHtml = computed(() => {
  if (props.contentHtml) return props.contentHtml
  if (props.contentMarkdown) return marked.parse(props.contentMarkdown)
  return ''
})

const hasContent = computed(() => !!(props.contentHtml || props.contentMarkdown))

function slugify(text, i) {
  const t = text.trim().toLowerCase().replace(/[^\w\u4e00-\u9fa5]+/g, '-')
  return `${t || 'h'}-${i}`
}

function postProcess() {
  const root = bodyRef.value
  if (!root) return

  // 標題：建立 id 並蒐集為大綱
  const hs = [...root.querySelectorAll('h2, h3, h4')]
  headings.value = hs.map((h, i) => {
    if (!h.id) h.id = slugify(h.textContent, i)
    h.classList.add('anchor-head')
    return { id: h.id, level: Number(h.tagName.slice(1)), text: h.textContent.trim() }
  })

  // 圖片：點擊放大預覽
  root.querySelectorAll('img').forEach((img) => {
    img.loading = 'lazy'
    img.style.cursor = 'zoom-in'
    img.onclick = () => {
      viewerSrc.value = img.currentSrc || img.src
      viewerVisible.value = true
    }
  })

  // 影片：確保可播放、響應式
  root.querySelectorAll('video').forEach((v) => {
    v.setAttribute('controls', '')
    v.setAttribute('playsinline', '')
    v.classList.add('rvideo')
  })

  // 連結：外開 + 附件下載樣式
  root.querySelectorAll('a').forEach((a) => {
    const href = a.getAttribute('href') || ''
    a.target = '_blank'
    a.rel = 'noopener noreferrer'
    if (/\.(pdf|zip|rar|7z|docx?|xlsx?|pptx?)($|\?)/i.test(href)) {
      a.classList.add('rfile')
      if (!a.textContent.trim()) a.textContent = '下載附件'
    }
  })
}

watch(renderHtml, () => {
  headings.value = []
  nextTick(postProcess)
}, { immediate: true })

function jumpTo(id) {
  const el = document.getElementById(id)
  if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' })
}
</script>

<template>
  <div class="mr">
    <div ref="bodyRef" class="mr-content">
      <!-- 面包屑導航 -->
      <nav v-if="breadcrumb.length" class="breadcrumb">
        <span
          v-for="(item, idx) in breadcrumb"
          :key="item.id"
          class="crumb"
        >
          <span v-if="idx > 0" class="crumb-sep">›</span>
          <a
            v-if="idx < breadcrumb.length - 1"
            class="crumb-link"
            @click="emit('navigate', item.id)"
          >{{ item.title }}</a>
          <span v-else class="crumb-current">{{ item.title }}</span>
        </span>
      </nav>

      <h1 v-if="title" class="mr-title">{{ title }}</h1>
      <div v-if="hasContent" class="prose" v-html="renderHtml" />
      <div v-else class="empty">此章節尚無內容</div>

      <!-- 上下章節導航 -->
      <div class="section-nav">
        <a
          v-if="prevSection"
          class="nav-prev"
          @click="emit('navigate', prevSection.id)"
        >
          <span class="nav-arrow">‹</span>
          <span class="nav-label">{{ prevSection.title }}</span>
        </a>
        <span v-else></span>
        <a
          v-if="nextSection"
          class="nav-next"
          @click="emit('navigate', nextSection.id)"
        >
          <span class="nav-label">{{ nextSection.title }}</span>
          <span class="nav-arrow">›</span>
        </a>
      </div>
    </div>

    <aside v-if="headings.length" class="mr-outline">
      <div class="ol-title">本頁目錄</div>
      <a
        v-for="h in headings"
        :key="h.id"
        class="ol-item"
        :class="'lv' + h.level"
        :title="h.text"
        @click="jumpTo(h.id)"
      >{{ h.text }}</a>
    </aside>

    <el-image-viewer
      v-if="viewerVisible"
      :url-list="[viewerSrc]"
      :z-index="3000"
      @close="viewerVisible = false"
    />
  </div>
</template>

<style scoped>
.mr {
  display: flex;
  gap: 24px;
  align-items: flex-start;
  justify-content: center;
  max-width: 1180px;
  margin: 0 auto;
}
.mr-content {
  flex: 1;
  min-width: 0;
}
.mr-title {
  font-size: 28px;
  font-weight: 700;
  margin: 0 0 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid #f0f0f0;
}
.empty {
  color: #86909c;
  padding: 60px 0;
  text-align: center;
}

/* 面包屑 */
.breadcrumb {
  margin-bottom: 16px;
  font-size: 13px;
  color: #86909c;
}
.crumb { display: inline-flex; align-items: center; }
.crumb-sep { margin: 0 8px; color: #c0c4cc; }
.crumb-link {
  color: #165dff;
  cursor: pointer;
  transition: color 0.15s;
}
.crumb-link:hover { color: #4080ff; text-decoration: underline; }
.crumb-current { color: #4e5969; font-weight: 500; }

/* 上下章節導航 */
.section-nav {
  display: flex;
  justify-content: space-between;
  align-items: stretch;
  margin-top: 40px;
  padding-top: 20px;
  border-top: 1px solid #f0f0f0;
  gap: 16px;
}
.nav-prev,
.nav-next {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  padding: 14px 20px;
  border: 1px solid #e5e6eb;
  border-radius: 10px;
  cursor: pointer;
  color: #4e5969;
  font-size: 14px;
  font-weight: 500;
  max-width: 45%;
  transition: all 0.2s;
  background: #fff;
}
.nav-prev:hover,
.nav-next:hover {
  border-color: #165dff;
  color: #165dff;
  background: #f0f5ff;
  box-shadow: 0 2px 8px rgba(22, 93, 255, 0.1);
}
.nav-arrow {
  font-size: 20px;
  color: #86909c;
  flex-shrink: 0;
}
.nav-prev:hover .nav-arrow,
.nav-next:hover .nav-arrow {
  color: #165dff;
}
.nav-label {
  font-size: 15px;
  font-weight: 600;
  color: #1f2329;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.nav-prev:hover .nav-label,
.nav-next:hover .nav-label {
  color: #165dff;
}

/* 大綱 */
.mr-outline {
  width: 220px;
  flex-shrink: 0;
  position: sticky;
  top: 16px;
  max-height: calc(100vh - 32px);
  overflow: auto;
  padding: 4px 0 4px 16px;
  border-left: 1px solid #f0f0f0;
}
.ol-title {
  font-size: 12px;
  color: #86909c;
  margin-bottom: 8px;
  letter-spacing: 0.5px;
}
.ol-item {
  display: block;
  font-size: 13px;
  color: #4e5969;
  padding: 4px 0;
  cursor: pointer;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  transition: color 0.15s;
}
.ol-item:hover { color: #165dff; }
.ol-item.lv3 { padding-left: 12px; font-size: 12.5px; }
.ol-item.lv4 { padding-left: 24px; font-size: 12px; color: #86909c; }

@media (max-width: 1100px) {
  .mr-outline { display: none; }
}
@media (max-width: 720px) {
  .mr { gap: 0; }
}

/* ---------- 正文 prose 樣式 ---------- */
.prose {
  line-height: 1.85;
  color: #1f2329;
  font-size: 15.5px;
  word-break: break-word;
}
.prose :deep(h2) {
  font-size: 22px; margin: 32px 0 12px; padding-top: 8px;
  border-top: 1px solid #f2f3f5;
}
.prose :deep(h3) { font-size: 18px; margin: 24px 0 8px; }
.prose :deep(h4) { font-size: 16px; margin: 18px 0 6px; }
.prose :deep(.anchor-head) { scroll-margin-top: 16px; }
.prose :deep(p) { margin: 12px 0; }
.prose :deep(ul),
.prose :deep(ol) { padding-left: 1.6em; margin: 12px 0; }
.prose :deep(li) { margin: 4px 0; }
.prose :deep(blockquote) {
  margin: 14px 0; padding: 8px 16px; color: #4e5969;
  background: #f7f8fa; border-left: 4px solid #165dff; border-radius: 0 4px 4px 0;
}
.prose :deep(code) {
  background: #f2f3f5; padding: 2px 6px; border-radius: 4px;
  font-family: 'SFMono-Regular', Consolas, monospace; font-size: 0.9em; color: #d6336c;
}
.prose :deep(pre) {
  background: #1f2329; color: #e8eaed; padding: 14px 16px; border-radius: 8px;
  overflow-x: auto; margin: 14px 0; font-size: 13.5px; line-height: 1.6;
}
.prose :deep(pre code) { background: none; color: inherit; padding: 0; }
.prose :deep(table) {
  border-collapse: collapse; width: 100%; margin: 14px 0; font-size: 14px;
}
.prose :deep(th),
.prose :deep(td) {
  border: 1px solid #e5e6eb; padding: 8px 12px; text-align: left;
}
.prose :deep(th) { background: #f7f8fa; font-weight: 600; }
.prose :deep(img) {
  max-width: 100%; height: auto; border-radius: 6px; margin: 10px 0;
  box-shadow: 0 1px 4px rgba(0,0,0,.06);
}
.prose :deep(.rvideo) {
  max-width: 100%; max-height: 70vh; border-radius: 6px; margin: 10px 0;
  background: #000;
}
.prose :deep(a) { color: #165dff; text-decoration: none; }
.prose :deep(a:hover) { text-decoration: underline; }
.prose :deep(.rfile) {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 4px 10px; border: 1px solid #c0d4ff; border-radius: 4px;
  background: #f0f5ff; font-size: 13px;
}
.prose :deep(hr) { border: none; border-top: 1px solid #f0f0f0; margin: 24px 0; }
</style>

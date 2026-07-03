<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { listPlatforms } from '@/api/manuals'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const { locale } = useI18n()
const auth = useAuthStore()
const loading = ref(false)
const platforms = ref([])

async function load() {
  loading.value = true
  try {
    const data = await listPlatforms()
    platforms.value = Array.isArray(data) ? data : data.results || []
  } finally {
    loading.value = false
  }
}

function open(p) {
  router.push({ name: 'reader', params: { slug: p.slug || p.id } })
}

function getTranslatedTitle(p) {
  const trans = p.translations?.find(t => t.language_code === locale.value)
  return trans?.title || p.title
}

function getTranslatedDescription(p) {
  const trans = p.translations?.find(t => t.language_code === locale.value)
  return trans?.description || p.description
}

onMounted(load)
</script>

<template>
  <div class="home">
    <div class="head">
      <h2>我的文檔</h2>
      <span class="hint">你好，{{ auth.user?.username }}。以下是你被授權查看的平臺文檔。</span>
    </div>

    <div v-loading="loading">
      <div v-if="platforms.length" class="grid">
        <el-card
          v-for="p in platforms"
          :key="p.id"
          shadow="hover"
          class="card"
          @click="open(p)"
        >
          <div class="cover" :style="!p.logo_url ? { background: 'linear-gradient(135deg,#165dff,#4080ff)' } : {}">
            <img v-if="p.logo_url" :src="p.logo_url" class="cover-logo" :alt="getTranslatedTitle(p)" />
            <span v-else class="cover-text">{{ getTranslatedTitle(p).charAt(0) }}</span>
          </div>
          <div class="info">
            <div class="title">{{ getTranslatedTitle(p) }}</div>
            <div class="desc">{{ getTranslatedDescription(p) || '（無説明）' }}</div>
            <div class="meta">
              <el-tag size="small">{{ p.section_count }} 章節</el-tag>
              <el-tag v-if="p.can_edit" size="small" type="warning">可編輯</el-tag>
            </div>
          </div>
        </el-card>
      </div>
      <el-empty v-else description="目前沒有授權給你的文檔" />
    </div>
  </div>
</template>

<style scoped>
.head {
  display: flex;
  align-items: baseline;
  gap: 12px;
  margin-bottom: 20px;
}
.head h2 { margin: 0; }
.hint { color: #86909c; font-size: 13px; }
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 16px;
}
.card {
  cursor: pointer;
  border-radius: 10px;
  transition: transform 0.15s;
}
.card:hover { transform: translateY(-3px); }
.card :deep(.el-card__body) { padding: 0; }
.cover {
  height: 100px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
}
.cover-text { font-size: 36px; font-weight: 700; }
.cover-logo { max-width: 80%; max-height: 80px; object-fit: contain; }
.info { padding: 12px 14px; text-align: center; }
.title { font-weight: 600; font-size: 15px; margin-bottom: 4px; }
.desc {
  color: #86909c; font-size: 13px; min-height: 36px;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
}
.meta { margin-top: 8px; display: flex; gap: 6px; justify-content: center; }
</style>

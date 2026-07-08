<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { listPlatforms } from '@/api/manuals'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const { t, locale } = useI18n()
const auth = useAuthStore()
const loading = ref(false)
const platforms = ref([])
const viewMode = ref('grid')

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
      <h2>{{ t('home.title') }}</h2>
      <span class="hint">{{ t('home.hint', { name: auth.user?.username }) }}</span>
      <div class="view-toggle">
        <el-tooltip :content="t('home.gridView')" placement="top">
          <el-button :type="viewMode === 'grid' ? 'primary' : ''" link @click="viewMode = 'grid'">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><path d="M3 3h8v8H3V3zm0 10h8v8H3v-8zm10-10h8v8h-8V3zm0 10h8v8h-8v-8z"/></svg>
          </el-button>
        </el-tooltip>
        <el-tooltip :content="t('home.listView')" placement="top">
          <el-button :type="viewMode === 'list' ? 'primary' : ''" link @click="viewMode = 'list'">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><path d="M3 4h18v2H3V4zm0 7h18v2H3v-2zm0 7h18v2H3v-2z"/></svg>
          </el-button>
        </el-tooltip>
      </div>
    </div>

    <div v-loading="loading">
      <!-- 網格視圖 -->
      <div v-if="platforms.length && viewMode === 'grid'" class="grid">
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
            <div class="desc">{{ getTranslatedDescription(p) || t('common.untitled') }}</div>
            <div class="meta">
              <el-tag size="small">{{ t('home.sections', { count: p.section_count }) }}</el-tag>
              <el-tag v-if="p.can_edit" size="small" type="warning">{{ t('home.editable') }}</el-tag>
            </div>
          </div>
        </el-card>
      </div>

      <!-- 列表視圖 -->
      <el-table v-else-if="platforms.length && viewMode === 'list'" :data="platforms" border stripe class="list-table" @row-click="open">
        <el-table-column :label="t('platform.logo')" width="64" align="center">
          <template #default="{ row }">
            <img v-if="row.logo_url" :src="row.logo_url" class="list-logo" :alt="row.title" />
            <span v-else class="muted">—</span>
          </template>
        </el-table-column>
        <el-table-column :label="t('platform.title')" min-width="180">
          <template #default="{ row }">
            <span class="list-title">{{ getTranslatedTitle(row) }}</span>
          </template>
        </el-table-column>
        <el-table-column :label="t('platform.description')" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="list-desc">{{ getTranslatedDescription(row) || t('common.untitled') }}</span>
          </template>
        </el-table-column>
        <el-table-column :label="t('platform.websiteUrl')" min-width="180">
          <template #default="{ row }">
            <a v-if="row.website_url" :href="row.website_url" target="_blank" class="website-link">{{ row.website_url }}</a>
            <span v-else class="muted">—</span>
          </template>
        </el-table-column>
        <el-table-column :label="t('platform.sectionCount')" width="90" align="center">
          <template #default="{ row }">{{ row.section_count }}</template>
        </el-table-column>
        <el-table-column :label="t('platform.status')" width="90" align="center">
          <template #default="{ row }">
            <el-tag :type="row.is_published ? 'success' : 'info'" effect="plain" size="small">
              {{ row.is_published ? t('platform.published') : t('platform.draft') }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column :label="t('common.actions')" width="100" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.can_edit" size="small" type="warning">{{ t('home.editable') }}</el-tag>
          </template>
        </el-table-column>
      </el-table>

      <el-empty v-else :description="t('home.empty')" />
    </div>
  </div>
</template>

<style scoped>
.head {
  display: flex;
  align-items: baseline;
  gap: 12px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}
.head h2 { margin: 0; }
.hint { color: #86909c; font-size: 13px; }
.view-toggle { margin-left: auto; display: flex; gap: 4px; }
.view-toggle .el-button { padding: 4px; }
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: 12px;
}
.card {
  cursor: pointer;
  border-radius: 8px;
  transition: transform 0.15s;
}
.card:hover { transform: translateY(-2px); }
.card :deep(.el-card__body) { padding: 0; }
.cover {
  height: 72px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
}
.cover-text { font-size: 28px; font-weight: 700; }
.cover-logo { max-width: 70%; max-height: 56px; object-fit: contain; }
.info { padding: 8px 10px; text-align: center; }
.title { font-weight: 600; font-size: 13px; margin-bottom: 2px; }
.desc {
  color: #86909c; font-size: 12px; min-height: 28px;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
}
.meta { margin-top: 8px; display: flex; gap: 4px; justify-content: center; }

/* 列表視圖 */
.list-table { cursor: pointer; border-radius: 8px; }
.list-table :deep(.el-table__row) { cursor: pointer; }
.list-table :deep(.el-table__row:hover) { background: #f5f7fa; }
.list-logo { width: 40px; height: 40px; object-fit: contain; border-radius: 6px; border: 1px solid #f0f0f0; padding: 2px; }
.list-title { font-weight: 600; font-size: 14px; }
.list-desc { color: #86909c; font-size: 13px; }
.muted { color: #c0c4cc; }
.website-link { color: #165dff; text-decoration: none; font-size: 13px; }
.website-link:hover { text-decoration: underline; }
</style>

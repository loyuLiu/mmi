<script setup>
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { CircleCheck, CircleClose, Loading } from '@element-plus/icons-vue'
import {
  PROVIDERS, getActiveProvider, setActiveProvider,
  getProviderKeys, setProviderKeys, translate,
  getTestStatus, setTestStatus,
} from '@/utils/translationService'

const { t } = useI18n()
const visible = defineModel({ type: Boolean })
const activeProvider = ref(getActiveProvider())
const keys = ref({})

const providerList = Object.entries(PROVIDERS).map(([id, p]) => ({ id, ...p }))
const currentFields = ref([])

// 測試狀態: null=未測試, 'testing'=測試中, 'ok'=可用, 'fail'=失敗
const testStatus = ref(null)
const testMessage = ref('')

watch(visible, (val) => {
  if (val) {
    activeProvider.value = getActiveProvider()
    loadKeys()
    testStatus.value = null
    testMessage.value = ''
  }
})

watch(activeProvider, () => {
  loadKeys()
  testStatus.value = null
  testMessage.value = ''
  setTestStatus(activeProvider.value, null)
})

function loadKeys() {
  const p = PROVIDERS[activeProvider.value]
  if (!p) return
  currentFields.value = p.fields
  keys.value = getProviderKeys(activeProvider.value)
}

function onKeyInput(field, val) {
  keys.value[field] = val
  testStatus.value = null
}

async function testProvider() {
  // 先保存當前 keys 再測試
  setProviderKeys(activeProvider.value, keys.value)
  testStatus.value = 'testing'
  testMessage.value = ''
  try {
    const result = await translate('Hello world', 'zh-hans', {
      provider: activeProvider.value,
      sourceLang: 'en',
    })
    if (result && result !== 'Hello world') {
      testStatus.value = 'ok'
      testMessage.value = result
      setTestStatus(activeProvider.value, 'ok')
    } else {
      testStatus.value = 'fail'
      testMessage.value = t('translationSettings.testNoChange')
      setTestStatus(activeProvider.value, 'fail')
    }
  } catch (e) {
    testStatus.value = 'fail'
    testMessage.value = e.message || t('translationSettings.testFailed')
    setTestStatus(activeProvider.value, 'fail')
  }
}

function save() {
  setActiveProvider(activeProvider.value)
  setProviderKeys(activeProvider.value, keys.value)
  ElMessage.success(t('translationSettings.saved'))
  visible.value = false
}
</script>

<template>
  <el-dialog
    v-model="visible"
    :title="t('translationSettings.title')"
    width="500px"
    :close-on-click-modal="false"
  >
    <el-form label-width="100px">
      <el-form-item :label="t('translationSettings.provider')">
        <el-select v-model="activeProvider" style="width: 100%">
          <el-option
            v-for="p in providerList"
            :key="p.id"
            :label="p.name"
            :value="p.id"
          >
            <span>{{ p.name }}</span>
            <el-tag v-if="!p.needsKey" size="small" type="success" style="margin-left: 8px">
              {{ t('translationSettings.free') }}
            </el-tag>
            <el-tag v-if="getTestStatus(p.id) === 'ok'" size="small" type="success" style="margin-left: 4px">
              ✓ {{ t('translationSettings.available') }}
            </el-tag>
            <el-tag v-else-if="getTestStatus(p.id) === 'fail'" size="small" type="danger" style="margin-left: 4px">
              ✗ {{ t('translationSettings.unavailable') }}
            </el-tag>
          </el-option>
        </el-select>
      </el-form-item>

      <template v-if="currentFields.length">
        <el-form-item
          v-for="field in currentFields"
          :key="field.key"
          :label="field.label"
        >
          <el-input
            :model-value="keys[field.key] || ''"
            :placeholder="field.label"
            show-password
            @update:model-value="onKeyInput(field.key, $event)"
          />
        </el-form-item>
      </template>

      <el-alert
        v-if="activeProvider === 'mymemory'"
        :title="t('translationSettings.mymemoryHint')"
        type="info"
        show-icon
        :closable="false"
        style="margin-bottom: 16px"
      />

      <!-- 測試按鈕 -->
      <el-form-item v-if="PROVIDERS[activeProvider]?.needsKey">
        <el-button
          type="warning"
          :loading="testStatus === 'testing'"
          @click="testProvider"
        >
          {{ t('translationSettings.test') }}
        </el-button>
      </el-form-item>

      <!-- 測試結果 -->
      <div v-if="testStatus && testStatus !== 'testing'" class="test-result">
        <el-alert
          v-if="testStatus === 'ok'"
          type="success"
          :closable="false"
          show-icon
        >
          <template #title>
            <span class="test-title">
              <el-icon><CircleCheck /></el-icon>
              {{ t('translationSettings.testSuccess') }}
            </span>
          </template>
          <template #default>
            <span class="test-preview">{{ testMessage }}</span>
          </template>
        </el-alert>
        <el-alert
          v-else
          type="error"
          :closable="false"
          show-icon
        >
          <template #title>
            <span class="test-title">
              <el-icon><CircleClose /></el-icon>
              {{ t('translationSettings.testFail') }}
            </span>
          </template>
          <template #default>
            <span class="test-preview">{{ testMessage }}</span>
          </template>
        </el-alert>
      </div>
    </el-form>

    <template #footer>
      <el-button @click="visible = false">{{ t('common.cancel') }}</el-button>
      <el-button type="primary" @click="save">{{ t('common.save') }}</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.test-result {
  margin-top: 8px;
}
.test-title {
  display: flex;
  align-items: center;
  gap: 6px;
}
.test-preview {
  font-size: 13px;
  color: #606266;
  word-break: break-all;
}
</style>

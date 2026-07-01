<script setup>
import { useRouter } from 'vue-router'
const router = useRouter()
</script>

<template>
  <div class="nf">
    <h1>404</h1>
    <p>找不到頁面</p>
    <el-button type="primary" @click="router.push('/')">返回首頁</el-button>
  </div>
</template>

<style scoped>
.nf {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
}
.nf h1 {
  font-size: 64px;
  margin: 0;
  color: #165dff;
}
</style>

<template>
  <div class="app-container">
    <header class="app-header">
      <div class="header-content">
        <div class="logo">
          <el-icon :size="28" style="margin-right: 10px"><Collection /></el-icon>
          <span class="title">AutoCrawl</span>
          <span class="subtitle">智能网页采集系统</span>
        </div>
      </div>
    </header>

    <main class="app-main">
      <div class="content-wrapper">
        <CrawlForm @submit="handleSubmit" :loading="loading" />
        <ResultView v-if="result" :result="result" />
      </div>
    </main>

    <footer class="app-footer">
      <span>Powered by 中康科技</span>
    </footer>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { Collection } from "@element-plus/icons-vue";
import CrawlForm from "./components/CrawlForm.vue";
import ResultView from "./components/ResultView.vue";
import { submitCrawl, type CrawlRequest, type CrawlResponse } from "./api/crawl";
import { ElMessage } from "element-plus";

const loading = ref(false);
const result = ref<CrawlResponse | null>(null);

async function handleSubmit(req: CrawlRequest) {
  loading.value = true;
  result.value = null;
  try {
    result.value = await submitCrawl(req);
    if (!result.value.success) {
      ElMessage.error(result.value.message);
    } else {
      ElMessage.success("采集完成");
    }
  } catch (e: any) {
    ElMessage.error("请求失败：" + (e.response?.data?.detail || e.message));
  } finally {
    loading.value = false;
  }
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  min-height: 100vh;
}

.app-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.app-header {
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  position: sticky;
  top: 0;
  z-index: 100;
}

.header-content {
  max-width: 1000px;
  margin: 0 auto;
  padding: 16px 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.logo {
  display: flex;
  align-items: center;
  color: #667eea;
}

.logo .title {
  font-size: 24px;
  font-weight: 700;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.logo .subtitle {
  font-size: 14px;
  color: #909399;
  margin-left: 12px;
  padding-left: 12px;
  border-left: 1px solid #dcdfe6;
}

.app-main {
  flex: 1;
  padding: 32px 24px;
}

.content-wrapper {
  max-width: 1000px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.app-footer {
  background: rgba(255, 255, 255, 0.1);
  color: rgba(255, 255, 255, 0.7);
  text-align: center;
  padding: 16px;
  font-size: 13px;
}
</style>

<template>
  <el-card class="result-card" shadow="always">
    <template #header>
      <div class="card-header">
        <div class="header-left">
          <el-icon :size="20"><DataAnalysis /></el-icon>
          <span>采集结果</span>
          <el-tag
            v-if="result.success && result.data.length > 0"
            type="success"
            size="small"
            effect="plain"
          >
            {{ result.data.length }} 条数据
          </el-tag>
        </div>
        <el-button
          v-if="result.success && result.download_url"
          type="success"
          :icon="Download"
          round
          @click="handleDownload"
        >
          下载 Excel
        </el-button>
      </div>
    </template>

    <div class="result-content">
      <el-alert
        :title="result.message"
        :type="result.success ? 'success' : 'error'"
        show-icon
        :closable="false"
        class="result-alert"
      />

      <div v-if="result.data && result.data.length > 0" class="table-wrapper">
        <el-table
          :data="result.data"
          stripe
          class="data-table"
          max-height="480"
          :header-cell-style="{
            background: '#f8f9fc',
            color: '#303133',
            fontWeight: '600',
            fontSize: '14px'
          }"
        >
          <el-table-column
            type="index"
            label="#"
            width="60"
            align="center"
          />
          <el-table-column
            v-for="col in columns"
            :key="col"
            :prop="col"
            :label="col"
            min-width="180"
            show-overflow-tooltip
          >
            <template #default="{ row }">
              <span v-if="isUrl(row[col])" class="link-cell">
                <a :href="row[col]" target="_blank" rel="noopener">
                  {{ row[col] }}
                </a>
              </span>
              <span v-else>{{ row[col] }}</span>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <el-empty
        v-else-if="result.success"
        description="未提取到数据"
        :image-size="120"
      />
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { DataAnalysis, Download } from "@element-plus/icons-vue";
import type { CrawlResponse } from "../api/crawl";

const props = defineProps<{ result: CrawlResponse }>();

const columns = computed(() => {
  if (!props.result.data || props.result.data.length === 0) return [];
  return Object.keys(props.result.data[0]);
});

function isUrl(value: string): boolean {
  if (!value || typeof value !== 'string') return false;
  return value.startsWith('http://') || value.startsWith('https://');
}

function handleDownload() {
  window.open(props.result.download_url, "_blank");
}
</script>

<style scoped>
.result-card {
  border-radius: 16px;
  border: none;
  overflow: hidden;
}

.result-card :deep(.el-card__header) {
  background: #fff;
  border-bottom: 1px solid #ebeef5;
  padding: 20px 24px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.header-left .el-icon {
  color: #667eea;
}

.result-card :deep(.el-card__body) {
  padding: 24px;
}

.result-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.result-alert {
  border-radius: 10px;
}

.result-alert :deep(.el-alert__title) {
  font-size: 14px;
}

.table-wrapper {
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid #ebeef5;
}

.data-table {
  font-size: 14px;
}

.data-table :deep(.el-table__row) {
  transition: background 0.2s ease;
}

.data-table :deep(.el-table__row:hover > td) {
  background: #f0f2ff !important;
}

.data-table :deep(.el-table__cell) {
  padding: 14px 0;
}

.link-cell a {
  color: #667eea;
  text-decoration: none;
  transition: color 0.2s ease;
}

.link-cell a:hover {
  color: #764ba2;
  text-decoration: underline;
}
</style>

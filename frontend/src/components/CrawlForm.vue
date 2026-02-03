<template>
  <el-card class="form-card" shadow="always">
    <template #header>
      <div class="card-header">
        <div class="header-left">
          <el-icon :size="20" color="#667eea"><Edit /></el-icon>
          <span>配置采集任务</span>
        </div>
        <el-tag type="info" size="small">支持任意网页</el-tag>
      </div>
    </template>

    <el-form :model="form" label-position="top" class="crawl-form">
      <!-- URL 输入 -->
      <div class="form-section">
        <div class="section-title">
          <el-icon><Link /></el-icon>
          <span>目标网址</span>
        </div>
        <el-input
          v-model="form.url"
          placeholder="请输入要采集的网页地址，如 https://example.com/page"
          size="large"
          clearable
          class="url-input"
        >
          <template #prefix>
            <el-icon><ChromeFilled /></el-icon>
          </template>
        </el-input>
      </div>

      <!-- 字段定义 -->
      <div class="form-section">
        <div class="section-title">
          <el-icon><List /></el-icon>
          <span>采集字段</span>
          <span class="section-hint">定义需要从网页中提取的数据字段</span>
        </div>

        <div class="fields-container">
          <transition-group name="field-list" tag="div">
            <div
              v-for="(field, index) in form.fields"
              :key="index"
              class="field-card"
            >
              <div class="field-header">
                <span class="field-index">字段 {{ index + 1 }}</span>
                <el-button
                  v-if="form.fields.length > 1"
                  type="danger"
                  :icon="Delete"
                  circle
                  size="small"
                  @click="removeField(index)"
                />
              </div>

              <div class="field-inputs">
                <el-form-item label="字段名称" class="field-item">
                  <el-input
                    v-model="field.name"
                    placeholder="如：商品价格"
                    clearable
                  />
                </el-form-item>

                <el-form-item label="字段描述" class="field-item field-item-wide">
                  <el-input
                    v-model="field.description"
                    placeholder="描述该字段的内容，如：商品的销售价格，包含货币符号"
                    clearable
                  />
                </el-form-item>

                <el-form-item label="示例值" class="field-item">
                  <el-input
                    v-model="field.example"
                    placeholder="如：¥199.00（可选）"
                    clearable
                  />
                </el-form-item>
              </div>
            </div>
          </transition-group>
        </div>

        <el-button
          class="add-field-btn"
          @click="addField"
          :icon="Plus"
        >
          添加字段
        </el-button>
      </div>

      <!-- 提交按钮 -->
      <div class="submit-section">
        <el-button
          type="primary"
          size="large"
          :loading="loading"
          :icon="loading ? Loading : Search"
          @click="handleSubmit"
          class="submit-btn"
        >
          {{ loading ? "正在采集中..." : "开始采集" }}
        </el-button>
        <p class="submit-hint">采集过程可能需要一定时间，请耐心等待</p>
      </div>
    </el-form>
  </el-card>
</template>

<script setup lang="ts">
import { reactive } from "vue";
import {
  Edit,
  Link,
  List,
  Delete,
  Plus,
  Search,
  Loading,
  ChromeFilled,
} from "@element-plus/icons-vue";
import { ElMessage } from "element-plus";
import type { FieldDef } from "../api/crawl";

const props = defineProps<{ loading: boolean }>();
const emit = defineEmits<{ submit: [payload: { url: string; fields: FieldDef[] }] }>();

const form = reactive({
  url: "",
  fields: [{ name: "", description: "", example: "" }] as FieldDef[],
});

function addField() {
  form.fields.push({ name: "", description: "", example: "" });
}

function removeField(index: number) {
  form.fields.splice(index, 1);
}

function handleSubmit() {
  if (!form.url.trim()) {
    ElMessage.warning("请输入目标网址");
    return;
  }
  const validFields = form.fields.filter(
    (f) => f.name.trim() && f.description.trim()
  );
  if (validFields.length === 0) {
    ElMessage.warning("请至少定义一个有效的采集字段（名称和描述不能为空）");
    return;
  }
  emit("submit", { url: form.url.trim(), fields: validFields });
}
</script>

<style scoped>
.form-card {
  border-radius: 16px;
  border: none;
  overflow: hidden;
}

.form-card :deep(.el-card__header) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-bottom: none;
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
  color: #fff;
  font-size: 18px;
  font-weight: 600;
}

.form-card :deep(.el-card__body) {
  padding: 24px;
}

.crawl-form {
  display: flex;
  flex-direction: column;
  gap: 28px;
}

.form-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.section-hint {
  font-size: 13px;
  font-weight: 400;
  color: #909399;
  margin-left: 8px;
}

.url-input :deep(.el-input__wrapper) {
  border-radius: 10px;
  box-shadow: 0 0 0 1px #dcdfe6 inset;
}

.url-input :deep(.el-input__wrapper):hover {
  box-shadow: 0 0 0 1px #c0c4cc inset;
}

.url-input :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 1px #667eea inset;
}

.fields-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.field-card {
  background: #f8f9fc;
  border-radius: 12px;
  padding: 20px;
  border: 1px solid #ebeef5;
  transition: all 0.3s ease;
}

.field-card:hover {
  border-color: #d4d7de;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
}

.field-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.field-index {
  font-size: 13px;
  font-weight: 600;
  color: #667eea;
  background: rgba(102, 126, 234, 0.1);
  padding: 4px 12px;
  border-radius: 20px;
}

.field-inputs {
  display: grid;
  grid-template-columns: 1fr 2fr 1fr;
  gap: 16px;
}

.field-item {
  margin-bottom: 0;
}

.field-item :deep(.el-form-item__label) {
  font-size: 13px;
  color: #606266;
  padding-bottom: 6px;
}

.field-item :deep(.el-input__wrapper) {
  border-radius: 8px;
}

.add-field-btn {
  width: 100%;
  border-style: dashed;
  border-radius: 10px;
  height: 44px;
  font-size: 14px;
  color: #667eea;
  border-color: #667eea;
}

.add-field-btn:hover {
  background: rgba(102, 126, 234, 0.05);
}

.submit-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  padding-top: 8px;
}

.submit-btn {
  width: 100%;
  max-width: 320px;
  height: 48px;
  font-size: 16px;
  border-radius: 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  box-shadow: 0 4px 16px rgba(102, 126, 234, 0.4);
  transition: all 0.3s ease;
}

.submit-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(102, 126, 234, 0.5);
}

.submit-hint {
  font-size: 13px;
  color: #909399;
}

/* 动画 */
.field-list-enter-active,
.field-list-leave-active {
  transition: all 0.3s ease;
}

.field-list-enter-from,
.field-list-leave-to {
  opacity: 0;
  transform: translateX(-20px);
}

@media (max-width: 768px) {
  .field-inputs {
    grid-template-columns: 1fr;
  }
}
</style>

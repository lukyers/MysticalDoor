<script setup lang="ts">
import { computed } from 'vue'
import type { QmdjPattern } from '../api'

const props = defineProps<{
  patterns: QmdjPattern[]
  activePattern?: string | null
}>()

const emit = defineEmits<{
  (e: 'select-pattern', pattern: QmdjPattern): void
}>()

const luckyPatterns = computed(() =>
  props.patterns.filter((p) => p.pattern_type === '吉')
)

const unluckyPatterns = computed(() =>
  props.patterns.filter((p) => p.pattern_type === '凶')
)

function isActive(pattern: QmdjPattern): boolean {
  return props.activePattern === pattern.name
}
</script>

<template>
  <div class="pattern-list">
    <!-- 吉格 -->
    <div v-if="luckyPatterns.length" class="pattern-group">
      <div class="group-header lucky-header">
        <span class="group-icon">&#x2728;</span>
        <span class="group-title">吉格</span>
        <span class="group-count">{{ luckyPatterns.length }}</span>
      </div>
      <div class="pattern-items">
        <div
          v-for="pat in luckyPatterns"
          :key="pat.name"
          :class="['pattern-item', 'lucky-item', { active: isActive(pat) }]"
          @click="emit('select-pattern', pat)"
        >
          <div class="item-main">
            <span class="item-name">{{ pat.name }}</span>
            <span class="item-palace">{{ pat.palace }}宫</span>
          </div>
          <div class="item-desc">{{ pat.description }}</div>
        </div>
      </div>
    </div>

    <!-- 凶格 -->
    <div v-if="unluckyPatterns.length" class="pattern-group">
      <div class="group-header unlucky-header">
        <span class="group-icon">&#x26A0;</span>
        <span class="group-title">凶格</span>
        <span class="group-count">{{ unluckyPatterns.length }}</span>
      </div>
      <div class="pattern-items">
        <div
          v-for="pat in unluckyPatterns"
          :key="pat.name"
          :class="['pattern-item', 'unlucky-item', { active: isActive(pat) }]"
          @click="emit('select-pattern', pat)"
        >
          <div class="item-main">
            <span class="item-name">{{ pat.name }}</span>
            <span class="item-palace">{{ pat.palace }}宫</span>
          </div>
          <div class="item-desc">{{ pat.description }}</div>
        </div>
      </div>
    </div>

    <!-- 无格局 -->
    <div v-if="!patterns.length" class="empty-tip">
      暂无格局信息
    </div>
  </div>
</template>

<style scoped>
.pattern-list {
  font-family: 'PingFang SC', 'Microsoft YaHei', 'Noto Sans SC', sans-serif;
  color: #e0d8c8;
}

.pattern-group {
  margin-bottom: 16px;
}

.group-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 4px 4px 0 0;
  font-size: 14px;
  font-weight: 600;
}

.lucky-header {
  background: rgba(0, 255, 136, 0.08);
  border-bottom: 2px solid rgba(0, 255, 136, 0.3);
  color: #00ff88;
}

.unlucky-header {
  background: rgba(255, 68, 68, 0.08);
  border-bottom: 2px solid rgba(255, 68, 68, 0.3);
  color: #ff4444;
}

.group-icon {
  font-size: 14px;
}

.group-title {
  flex: 1;
}

.group-count {
  font-size: 12px;
  padding: 1px 8px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.06);
}

.pattern-items {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 8px 0;
}

.pattern-item {
  padding: 10px 12px;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s ease;
  border-left: 3px solid transparent;
}

.pattern-item:hover {
  transform: translateX(4px);
}

.pattern-item.active {
  transform: translateX(4px);
}

.lucky-item {
  background: rgba(0, 255, 136, 0.04);
  border-left-color: rgba(0, 255, 136, 0.3);
}

.lucky-item:hover,
.lucky-item.active {
  background: rgba(0, 255, 136, 0.1);
  border-left-color: #00ff88;
}

.unlucky-item {
  background: rgba(255, 68, 68, 0.04);
  border-left-color: rgba(255, 68, 68, 0.3);
}

.unlucky-item:hover,
.unlucky-item.active {
  background: rgba(255, 68, 68, 0.1);
  border-left-color: #ff4444;
}

.item-main {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 4px;
}

.item-name {
  font-size: 14px;
  font-weight: 600;
}

.lucky-item .item-name {
  color: #00ff88;
}

.unlucky-item .item-name {
  color: #ff4444;
}

.item-palace {
  font-size: 12px;
  color: #7a6e5a;
  padding: 1px 6px;
  background: rgba(212, 175, 55, 0.08);
  border-radius: 3px;
}

.item-desc {
  font-size: 12px;
  color: #9a8e7a;
  line-height: 1.5;
}

.empty-tip {
  text-align: center;
  padding: 24px;
  color: #5a5245;
  font-size: 14px;
}
</style>

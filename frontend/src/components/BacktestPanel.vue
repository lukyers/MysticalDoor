<script setup lang="ts">
import { computed, ref } from 'vue'
import StatsCard from './StatsCard.vue'
import type { BacktestReport, PatternStat } from '../types/stock'

const props = defineProps<{
  report: BacktestReport
}>()

// 排序字段
const sortKey = ref<'hit_rate' | 'avg_change' | 'total'>('hit_rate')
const sortOrder = ref<'asc' | 'desc'>('desc')

// 排序后的格局统计
const sortedPatterns = computed(() => {
  const entries = Object.entries(props.report.pattern_stats) as [string, PatternStat][]
  return entries.sort((a, b) => {
    const valA = a[1][sortKey.value]
    const valB = b[1][sortKey.value]
    return sortOrder.value === 'desc' ? valB - valA : valA - valB
  })
})

function toggleSort(key: 'hit_rate' | 'avg_change' | 'total') {
  if (sortKey.value === key) {
    sortOrder.value = sortOrder.value === 'desc' ? 'asc' : 'desc'
  } else {
    sortKey.value = key
    sortOrder.value = 'desc'
  }
}

function getSortIndicator(key: string): string {
  if (sortKey.value !== key) return ''
  return sortOrder.value === 'desc' ? ' ▼' : ' ▲'
}

// 格局趋势
function patternTrend(stat: PatternStat): 'up' | 'down' | 'neutral' {
  if (stat.hit_rate > 55) return 'up'
  if (stat.hit_rate < 45) return 'down'
  return 'neutral'
}

// 上涨比
const upRatio = computed(() => {
  if (props.report.total_days === 0) return '0%'
  return ((props.report.up_days / props.report.total_days) * 100).toFixed(1) + '%'
})

// 下跌比
const downRatio = computed(() => {
  if (props.report.total_days === 0) return '0%'
  return ((props.report.down_days / props.report.total_days) * 100).toFixed(1) + '%'
})

// 平均涨跌幅趋势
const avgTrend = computed((): 'up' | 'down' | 'neutral' => {
  if (props.report.avg_change > 0) return 'up'
  if (props.report.avg_change < 0) return 'down'
  return 'neutral'
})
</script>

<template>
  <div class="backtest-panel">
    <!-- 概览卡片 -->
    <div class="overview-grid">
      <StatsCard
        title="总交易日"
        :value="report.total_days"
        subtitle="回测周期"
        icon="&#9783;"
        trend="neutral"
      />
      <StatsCard
        title="上涨日"
        :value="report.up_days"
        :subtitle="'占比 ' + upRatio"
        icon="&#9650;"
        trend="up"
      />
      <StatsCard
        title="下跌日"
        :value="report.down_days"
        :subtitle="'占比 ' + downRatio"
        icon="&#9660;"
        trend="down"
      />
      <StatsCard
        title="平均涨跌幅"
        :value="(report.avg_change >= 0 ? '+' : '') + report.avg_change.toFixed(4) + '%'"
        :subtitle="report.avg_change >= 0 ? '整体偏多' : '整体偏空'"
        icon="&#9670;"
        :trend="avgTrend"
      />
    </div>

    <!-- 格局命中率排行 -->
    <div class="pattern-table-section">
      <h3 class="section-title">格局命中率排行</h3>
      <div class="table-wrapper">
        <table class="pattern-table">
          <thead>
            <tr>
              <th>格局名称</th>
              <th class="sortable" @click="toggleSort('total')">
                出现次数{{ getSortIndicator('total') }}
              </th>
              <th>上涨次数</th>
              <th>下跌次数</th>
              <th class="sortable" @click="toggleSort('hit_rate')">
                命中率{{ getSortIndicator('hit_rate') }}
              </th>
              <th class="sortable" @click="toggleSort('avg_change')">
                平均涨跌{{ getSortIndicator('avg_change') }}
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="[name, stat] in sortedPatterns" :key="name">
              <td class="pattern-name">{{ name }}</td>
              <td>{{ stat.total }}</td>
              <td class="text-up">{{ stat.up }}</td>
              <td class="text-down">{{ stat.down }}</td>
              <td>
                <div class="hit-rate-cell">
                  <div class="hit-rate-bar">
                    <div
                      class="hit-rate-fill"
                      :style="{ width: stat.hit_rate + '%', background: stat.hit_rate >= 55 ? '#00ff88' : stat.hit_rate < 45 ? '#c0392b' : '#D4AF37' }"
                    />
                  </div>
                  <span :class="['hit-rate-value', patternTrend(stat)]">
                    {{ stat.hit_rate.toFixed(1) }}%
                  </span>
                </div>
              </td>
              <td :class="stat.avg_change >= 0 ? 'text-up' : 'text-down'">
                {{ stat.avg_change >= 0 ? '+' : '' }}{{ stat.avg_change.toFixed(4) }}%
              </td>
            </tr>
            <tr v-if="sortedPatterns.length === 0">
              <td colspan="6" class="empty-row">暂无格局数据</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<style scoped>
.backtest-panel {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.overview-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

@media (max-width: 1024px) {
  .overview-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 480px) {
  .overview-grid {
    grid-template-columns: 1fr;
  }
}

.pattern-table-section {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 20px;
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--gold);
  margin: 0 0 16px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--border-color);
}

.table-wrapper {
  overflow-x: auto;
}

.pattern-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
}

.pattern-table th {
  padding: 10px 12px;
  text-align: left;
  color: var(--text-muted);
  font-weight: 500;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  border-bottom: 1px solid var(--border-color);
  white-space: nowrap;
}

.pattern-table th.sortable {
  cursor: pointer;
  user-select: none;
  transition: color 0.2s;
}

.pattern-table th.sortable:hover {
  color: var(--gold);
}

.pattern-table td {
  padding: 10px 12px;
  border-bottom: 1px solid rgba(42, 42, 69, 0.5);
  color: var(--text-primary);
}

.pattern-table tbody tr {
  transition: background 0.2s;
}

.pattern-table tbody tr:hover {
  background: rgba(212, 175, 55, 0.05);
}

.pattern-name {
  font-weight: 600;
  color: var(--gold);
  min-width: 100px;
}

.text-up {
  color: var(--green);
}

.text-down {
  color: var(--red);
}

.hit-rate-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}

.hit-rate-bar {
  width: 60px;
  height: 6px;
  background: rgba(255, 255, 255, 0.06);
  border-radius: 3px;
  overflow: hidden;
}

.hit-rate-fill {
  height: 100%;
  border-radius: 3px;
  transition: width 0.5s ease;
}

.hit-rate-value {
  font-weight: 600;
  font-size: 13px;
}

.hit-rate-value.up {
  color: var(--green);
}

.hit-rate-value.down {
  color: var(--red);
}

.hit-rate-value.neutral {
  color: var(--gold);
}

.empty-row {
  text-align: center;
  color: var(--text-muted);
  padding: 32px !important;
}
</style>

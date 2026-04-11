<script setup lang="ts">
import { ref, computed, shallowRef } from 'vue'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { BarChart, PieChart, ScatterChart } from 'echarts/charts'
import {
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent,
} from 'echarts/components'
import * as echarts from 'echarts/core'
import VChart from 'vue-echarts'
import { analysisApi } from '../api'
import BacktestPanel from '../components/BacktestPanel.vue'
import type { BacktestReport, PatternStat } from '../types/stock'

use([
  CanvasRenderer,
  BarChart,
  PieChart,
  ScatterChart,
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent,
])

// 参数
const stockCode = ref('000001')
const startDate = ref('')
const endDate = ref('')

// 默认日期范围: 近1年
const now = new Date()
const oneYearAgo = new Date(now.getFullYear() - 1, now.getMonth(), now.getDate())
startDate.value = oneYearAgo.toISOString().split('T')[0]
endDate.value = now.toISOString().split('T')[0]

// 状态
const loading = ref(false)
const error = ref<string | null>(null)
const report = shallowRef<BacktestReport | null>(null)

// 缓存 key，防止重复请求
const cacheKey = ref('')

// 是否已执行
const hasResult = computed(() => report.value !== null)

// ========== 格局命中率柱状图 ==========
const hitRateChartOption = computed(() => {
  if (!report.value) return {}
  const entries = Object.entries(report.value.pattern_stats) as [string, PatternStat][]
  const sorted = [...entries].sort((a, b) => b[1].hit_rate - a[1].hit_rate)
  const names = sorted.map(([name]) => name)
  const rates = sorted.map(([, stat]) => stat.hit_rate)

  return {
    backgroundColor: 'transparent',
    title: {
      text: '格局命中率',
      left: 'center',
      top: 5,
      textStyle: { color: '#D4AF37', fontSize: 14, fontWeight: 600 },
    },
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(22, 33, 62, 0.95)',
      borderColor: 'rgba(212, 175, 55, 0.3)',
      textStyle: { color: '#e0e0e0' },
      formatter: (params: any[]) => {
        const p = params[0]
        return `${p.name}<br/>命中率: <b>${p.value.toFixed(1)}%</b>`
      },
    },
    grid: { left: '3%', right: '6%', bottom: '3%', top: '16%', containLabel: true },
    xAxis: {
      type: 'value',
      max: 100,
      axisLabel: { color: '#6b6b80', formatter: '{value}%' },
      splitLine: { lineStyle: { color: '#2a2a45', type: 'dashed' } },
    },
    yAxis: {
      type: 'category',
      data: names,
      axisLabel: { color: '#a0a0b8', fontSize: 12 },
      axisLine: { lineStyle: { color: '#2a2a45' } },
    },
    series: [{
      type: 'bar',
      data: rates.map(r => ({
        value: r,
        itemStyle: {
          color: r >= 55
            ? new echarts.graphic.LinearGradient(0, 0, 1, 0, [
                { offset: 0, color: 'rgba(0, 255, 136, 0.7)' },
                { offset: 1, color: 'rgba(0, 255, 136, 0.3)' },
              ])
            : r < 45
            ? new echarts.graphic.LinearGradient(0, 0, 1, 0, [
                { offset: 0, color: 'rgba(192, 57, 43, 0.7)' },
                { offset: 1, color: 'rgba(192, 57, 43, 0.3)' },
              ])
            : new echarts.graphic.LinearGradient(0, 0, 1, 0, [
                { offset: 0, color: 'rgba(212, 175, 55, 0.7)' },
                { offset: 1, color: 'rgba(212, 175, 55, 0.3)' },
              ]),
          borderRadius: [0, 4, 4, 0],
        },
      })),
      barWidth: '60%',
    }],
  }
})

// ========== 八门涨跌统计图 ==========
const doorChartOption = computed(() => {
  if (!report.value) return {}
  const entries = Object.entries(report.value.pattern_stats) as [string, PatternStat][]
  const doorNames = ['休门', '生门', '伤门', '杜门', '景门', '死门', '惊门', '开门']
  const doorData = doorNames
    .map(name => {
      const stat = entries.find(([key]) => key.includes(name))
      return {
        name,
        value: stat ? stat[1].total : 0,
        up: stat ? stat[1].up : 0,
        down: stat ? stat[1].down : 0,
      }
    })
    .filter(d => d.value > 0)

  return {
    backgroundColor: 'transparent',
    title: {
      text: '八门涨跌统计',
      left: 'center',
      top: 5,
      textStyle: { color: '#D4AF37', fontSize: 14, fontWeight: 600 },
    },
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(22, 33, 62, 0.95)',
      borderColor: 'rgba(212, 175, 55, 0.3)',
      textStyle: { color: '#e0e0e0' },
      formatter: (params: any) => {
        const d = params.data
        return `${d.name}<br/>出现: ${d.value}次<br/>上涨: ${d.up}次 / 下跌: ${d.down}次`
      },
    },
    legend: {
      type: 'scroll',
      bottom: 5,
      textStyle: { color: '#a0a0b8', fontSize: 11 },
    },
    series: [{
      type: 'pie',
      radius: ['35%', '60%'],
      center: ['50%', '50%'],
      data: doorData.map(d => ({
        name: d.name,
        value: d.value,
        up: d.up,
        down: d.down,
        itemStyle: {
          color: d.up > d.down
            ? 'rgba(0, 255, 136, 0.7)'
            : 'rgba(192, 57, 43, 0.7)',
        },
      })),
      label: { color: '#a0a0b8', fontSize: 11 },
      emphasis: {
        itemStyle: {
          shadowBlur: 10,
          shadowColor: 'rgba(212, 175, 55, 0.3)',
        },
      },
    }],
  }
})

// ========== 局数 vs 涨跌幅散点图 ==========
const scatterChartOption = computed(() => {
  if (!report.value) return {}
  const entries = Object.entries(report.value.pattern_stats) as [string, PatternStat][]
  const scatterData = entries.map(([name, stat]) => [
    parseInt(name.replace(/[^0-9]/g, '')) || Math.random() * 9 + 1,
    stat.avg_change,
    stat.total,
    name,
  ])

  return {
    backgroundColor: 'transparent',
    title: {
      text: '局数 vs 平均涨跌幅',
      left: 'center',
      top: 5,
      textStyle: { color: '#D4AF37', fontSize: 14, fontWeight: 600 },
    },
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(22, 33, 62, 0.95)',
      borderColor: 'rgba(212, 175, 55, 0.3)',
      textStyle: { color: '#e0e0e0' },
      formatter: (params: any) => {
        const d = params.data
        return `${d[3]}<br/>局数: ${d[0]}<br/>平均涨跌: ${d[1].toFixed(4)}%<br/>出现: ${d[2]}次`
      },
    },
    grid: { left: '3%', right: '10%', bottom: '3%', top: '16%', containLabel: true },
    xAxis: {
      type: 'value',
      name: '局数',
      nameTextStyle: { color: '#6b6b80' },
      min: 0,
      max: 10,
      axisLabel: { color: '#6b6b80' },
      splitLine: { lineStyle: { color: '#2a2a45', type: 'dashed' } },
    },
    yAxis: {
      type: 'value',
      name: '平均涨跌幅(%)',
      nameTextStyle: { color: '#6b6b80' },
      axisLabel: { color: '#6b6b80', formatter: '{value}%' },
      splitLine: { lineStyle: { color: '#2a2a45', type: 'dashed' } },
    },
    series: [{
      type: 'scatter',
      data: scatterData,
      symbolSize: (val: number[]) => Math.max(8, Math.min(30, val[2] / 2)),
      itemStyle: {
        color: (params: any) => {
          const val = params.data[1]
          return val >= 0 ? 'rgba(0, 255, 136, 0.7)' : 'rgba(192, 57, 43, 0.7)'
        },
        borderColor: 'rgba(212, 175, 55, 0.4)',
        borderWidth: 1,
      },
    }],
  }
})

// ========== 显著性表格 ==========
const significanceList = computed(() => {
  if (!report.value) return []
  return Object.entries(report.value.significance)
    .map(([name, pValue]) => ({
      name,
      pValue,
      significant: pValue < 0.05,
    }))
    .sort((a, b) => a.pValue - b.pValue)
})

// ========== 执行回测 ==========
async function runBacktest() {
  if (!stockCode.value.trim()) {
    error.value = '请输入股票代码'
    return
  }

  const key = `${stockCode.value}-${startDate.value}-${endDate.value}`
  if (key === cacheKey.value && report.value) {
    return // 缓存命中，不重复请求
  }

  loading.value = true
  error.value = null
  report.value = null

  try {
    const result = await analysisApi.runBacktest(
      stockCode.value.trim(),
      startDate.value,
      endDate.value,
    )
    // 将 API 返回数据映射为 BacktestReport 格式
    const mappedReport: BacktestReport = {
      total_days: result.trades?.length ?? 0,
      up_days: result.trades?.filter((t: any) => t.action === 'buy').length ?? 0,
      down_days: result.trades?.filter((t: any) => t.action === 'sell').length ?? 0,
      avg_change: result.total_return ?? 0,
      pattern_stats: (result as any).pattern_stats ?? {},
      significance: (result as any).significance ?? {},
    }
    report.value = mappedReport
    cacheKey.value = key
  } catch (err) {
    error.value = err instanceof Error ? err.message : '回测请求失败'
  } finally {
    loading.value = false
  }
}

// ========== 导出 CSV ==========
function exportCSV() {
  if (!report.value) return

  const rows = [['格局名称', '出现次数', '上涨次数', '下跌次数', '命中率(%)', '平均涨跌幅(%)']]
  const entries = Object.entries(report.value.pattern_stats) as [string, PatternStat][]
  for (const [name, stat] of entries) {
    rows.push([
      name,
      String(stat.total),
      String(stat.up),
      String(stat.down),
      stat.hit_rate.toFixed(2),
      stat.avg_change.toFixed(4),
    ])
  }

  const csv = rows.map(r => r.join(',')).join('\n')
  const BOM = '\uFEFF'
  const blob = new Blob([BOM + csv], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `backtest_${stockCode.value}_${startDate.value}_${endDate.value}.csv`
  a.click()
  URL.revokeObjectURL(url)
}
</script>

<template>
  <div class="backtest-view">
    <!-- 页面标题 -->
    <div class="page-header">
      <h1 class="page-title">回测分析</h1>
      <p class="page-desc">基于奇门遁甲格局的历史回测与统计显著性检验</p>
    </div>

    <!-- 参数配置 -->
    <div class="config-panel">
      <div class="config-row">
        <div class="config-item">
          <label class="config-label">股票代码</label>
          <input
            v-model="stockCode"
            type="text"
            class="config-input"
            placeholder="如 000001"
          />
        </div>
        <div class="config-item">
          <label class="config-label">开始日期</label>
          <input
            v-model="startDate"
            type="date"
            class="config-input"
          />
        </div>
        <div class="config-item">
          <label class="config-label">结束日期</label>
          <input
            v-model="endDate"
            type="date"
            class="config-input"
          />
        </div>
        <div class="config-actions">
          <button
            class="btn-run"
            :disabled="loading"
            @click="runBacktest"
          >
            <span v-if="loading" class="btn-spinner" />
            {{ loading ? '执行中...' : '执行回测' }}
          </button>
          <button
            v-if="hasResult"
            class="btn-export"
            @click="exportCSV"
          >
            导出 CSV
          </button>
        </div>
      </div>
    </div>

    <!-- 进度条 -->
    <div v-if="loading" class="progress-bar">
      <div class="progress-fill" />
    </div>

    <!-- 错误提示 -->
    <div v-if="error" class="error-card">
      <span class="error-icon">&#9888;</span>
      {{ error }}
    </div>

    <!-- 结果展示 -->
    <template v-if="hasResult && report">
      <!-- 概览 + 格局排行 -->
      <BacktestPanel :report="report" />

      <!-- 图表区域 -->
      <div class="charts-grid">
        <div class="chart-card">
          <VChart
            class="chart-instance"
            :option="hitRateChartOption"
            :theme="'dark'"
            autoresize
          />
        </div>
        <div class="chart-card">
          <VChart
            class="chart-instance"
            :option="doorChartOption"
            :theme="'dark'"
            autoresize
          />
        </div>
      </div>

      <div class="chart-card chart-card-full">
        <VChart
          class="chart-instance chart-scatter"
          :option="scatterChartOption"
          :theme="'dark'"
          autoresize
        />
      </div>

      <!-- 统计显著性表格 -->
      <div class="significance-section">
        <h3 class="section-title">统计显著性检验</h3>
        <div class="table-wrapper">
          <table class="sig-table">
            <thead>
              <tr>
                <th>格局名称</th>
                <th>P-Value</th>
                <th>显著性</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in significanceList" :key="item.name">
                <td class="sig-name">{{ item.name }}</td>
                <td class="sig-pvalue">{{ item.pValue.toFixed(4) }}</td>
                <td>
                  <span :class="['sig-badge', item.significant ? 'sig-yes' : 'sig-no']">
                    {{ item.significant ? '显著' : '不显著' }}
                  </span>
                </td>
              </tr>
              <tr v-if="significanceList.length === 0">
                <td colspan="3" class="empty-row">暂无显著性数据</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>

    <!-- 空状态 -->
    <div v-else-if="!loading" class="empty-state">
      <div class="empty-icon">&#9830;</div>
      <p>配置参数后点击「执行回测」开始分析</p>
      <p class="empty-hint">建议选择至少1年以上的时间区间以获得统计意义</p>
    </div>
  </div>
</template>

<style scoped>
.backtest-view {
  max-width: 1200px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 28px;
}

.page-title {
  font-size: 24px;
  font-weight: 700;
  color: var(--gold);
  margin: 0 0 6px;
}

.page-desc {
  color: var(--text-secondary);
  font-size: 14px;
  margin: 0;
}

/* 配置面板 */
.config-panel {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 20px 24px;
  margin-bottom: 24px;
}

.config-row {
  display: flex;
  align-items: flex-end;
  gap: 16px;
  flex-wrap: wrap;
}

.config-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex: 1;
  min-width: 160px;
}

.config-label {
  font-size: 12px;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.config-input {
  padding: 9px 14px;
  background: var(--bg-input);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  color: var(--text-primary);
  font-size: 14px;
  outline: none;
  transition: border-color 0.2s;
  font-family: inherit;
}

.config-input:focus {
  border-color: var(--gold);
}

.config-actions {
  display: flex;
  gap: 10px;
  align-items: flex-end;
}

.btn-run {
  padding: 9px 28px;
  background: linear-gradient(135deg, #8B0000, #a02020);
  color: #fff;
  border: none;
  border-radius: var(--radius-sm);
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: var(--transition-normal);
  white-space: nowrap;
  display: flex;
  align-items: center;
  gap: 6px;
}

.btn-run:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(139, 0, 0, 0.4);
}

.btn-run:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-spinner {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.btn-export {
  padding: 9px 20px;
  background: transparent;
  color: var(--gold);
  border: 1px solid var(--gold);
  border-radius: var(--radius-sm);
  font-size: 14px;
  cursor: pointer;
  transition: var(--transition-normal);
  white-space: nowrap;
}

.btn-export:hover {
  background: var(--gold-light);
}

/* 进度条 */
.progress-bar {
  height: 3px;
  background: rgba(212, 175, 55, 0.15);
  border-radius: 2px;
  overflow: hidden;
  margin-bottom: 20px;
}

.progress-fill {
  height: 100%;
  width: 30%;
  background: var(--gold);
  border-radius: 2px;
  animation: progress-slide 1.5s ease-in-out infinite;
}

@keyframes progress-slide {
  0% { transform: translateX(-100%); }
  100% { transform: translateX(450%); }
}

/* 错误提示 */
.error-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 20px;
  background: rgba(139, 0, 0, 0.12);
  border: 1px solid rgba(192, 57, 43, 0.3);
  border-radius: var(--radius-sm);
  color: #ff6b6b;
  font-size: 14px;
  margin-bottom: 20px;
}

.error-icon {
  font-size: 18px;
}

/* 图表网格 */
.charts-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin-top: 24px;
}

.chart-card {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  overflow: hidden;
}

.chart-card-full {
  margin-top: 20px;
}

.chart-instance {
  width: 100%;
  height: 350px;
}

.chart-scatter {
  height: 320px;
}

@media (max-width: 768px) {
  .charts-grid {
    grid-template-columns: 1fr;
  }

  .config-row {
    flex-direction: column;
  }

  .config-item {
    min-width: 100%;
  }

  .config-actions {
    width: 100%;
    justify-content: stretch;
  }

  .btn-run, .btn-export {
    flex: 1;
    text-align: center;
    justify-content: center;
  }

  .chart-instance {
    height: 280px;
  }
}

/* 显著性表格 */
.significance-section {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 20px;
  margin-top: 24px;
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

.sig-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
}

.sig-table th {
  padding: 10px 16px;
  text-align: left;
  color: var(--text-muted);
  font-weight: 500;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  border-bottom: 1px solid var(--border-color);
}

.sig-table td {
  padding: 10px 16px;
  border-bottom: 1px solid rgba(42, 42, 69, 0.5);
  color: var(--text-primary);
}

.sig-table tbody tr:hover {
  background: rgba(212, 175, 55, 0.05);
}

.sig-name {
  font-weight: 600;
  color: var(--gold);
}

.sig-pvalue {
  font-family: var(--font-mono);
  color: var(--text-secondary);
}

.sig-badge {
  display: inline-block;
  padding: 2px 10px;
  border-radius: 10px;
  font-size: 12px;
  font-weight: 600;
}

.sig-yes {
  color: var(--green);
  background: var(--green-light);
}

.sig-no {
  color: var(--text-muted);
  background: rgba(107, 107, 128, 0.15);
}

.empty-row {
  text-align: center;
  color: var(--text-muted);
  padding: 32px !important;
}

/* 空状态 */
.empty-state {
  text-align: center;
  padding: 80px 24px;
  color: var(--text-muted);
}

.empty-icon {
  font-size: 48px;
  color: var(--gold);
  opacity: 0.3;
  margin-bottom: 16px;
}

.empty-hint {
  font-size: 13px;
  color: var(--text-muted);
  margin-top: 8px;
  opacity: 0.7;
}
</style>

<script setup lang="ts">
import { ref, computed, onMounted, watch, shallowRef } from 'vue'
import { useRoute } from 'vue-router'
import { stockApi, qmdjApi, type StockDaily as ApiStockDaily, type StockInfo, type QmdjPanData } from '../api'
import StockChart from '../components/StockChart.vue'
import JiuGong from '../components/JiuGong.vue'
import StatsCard from '../components/StatsCard.vue'
import type { StockDaily, StockAnnotation } from '../types/stock'

const route = useRoute()

// 股票参数
const code = ref((route.params.code as string) || '000001')
const stockList = ref<StockInfo[]>([])

// 数据状态
const dailyData = ref<StockDaily[]>([])
const annotations = ref<StockAnnotation[]>([])
const loading = ref(false)
const error = ref<string | null>(null)

// 选中的日期与排盘
const selectedDate = ref<string | null>(null)
const selectedPan = shallowRef<QmdjPanData | null>(null)
const panLoading = ref(false)

// 日期范围
const startDate = ref('')
const endDate = ref('')

// 默认加载上证指数近1年数据
const now = new Date()
const oneYearAgo = new Date(now.getFullYear() - 1, now.getMonth(), now.getDate())
startDate.value = oneYearAgo.toISOString().split('T')[0]
endDate.value = now.toISOString().split('T')[0]

// ========== 汇总统计 ==========
const summaryStats = computed(() => {
  if (dailyData.value.length === 0) return null
  const data = dailyData.value
  const totalDays = data.length
  const upDays = data.filter(d => d.change_pct > 0).length
  const downDays = data.filter(d => d.change_pct < 0).length
  const avgChange = data.reduce((sum, d) => sum + d.change_pct, 0) / totalDays
  return { totalDays, upDays, downDays, avgChange }
})

// ========== 加载股票数据 ==========
async function fetchStockData() {
  if (!code.value.trim()) return
  loading.value = true
  error.value = null
  dailyData.value = []
  annotations.value = []
  selectedDate.value = null
  selectedPan.value = null

  try {
    const result = await stockApi.getDaily(code.value.trim(), startDate.value, endDate.value)
    // 转换为组件所需格式
    dailyData.value = (result as ApiStockDaily[]).map(d => ({
      date: d.date,
      open: d.open,
      close: d.close,
      high: d.high,
      low: d.low,
      volume: d.volume,
      change_pct: ((d.close - d.open) / d.open) * 100,
    }))

    // 生成模拟标注 (格局变化日)
    generateAnnotations()
  } catch (err) {
    error.value = err instanceof Error ? err.message : '获取股票数据失败'
  } finally {
    loading.value = false
  }
}

// 生成标注: 在某些日期标记格局变化
function generateAnnotations() {
  const data = dailyData.value
  if (data.length < 10) return

  const marks: StockAnnotation[] = []
  // 每隔约20个交易日标注一次 (模拟格局变化)
  const step = Math.max(10, Math.floor(data.length / 12))
  let isYang = true

  for (let i = 0; i < data.length; i += step) {
    marks.push({
      date: data[i].date,
      label: isYang ? '阳遁' : '阴遁',
      color: isYang ? '#D4AF37' : '#8e44ad',
    })
    isYang = !isYang
  }

  annotations.value = marks
}

// ========== 选中日期获取排盘 ==========
async function handleSelectDate(date: string) {
  selectedDate.value = date
  panLoading.value = true
  selectedPan.value = null

  try {
    const d = new Date(date)
    const res = await qmdjApi.createPan(
      d.getFullYear(),
      d.getMonth() + 1,
      d.getDate(),
      12 // 默认午时
    )
    selectedPan.value = res as unknown as QmdjPanData
  } catch (err) {
    console.error('获取排盘失败:', err)
  } finally {
    panLoading.value = false
  }
}

// ========== 初始化 ==========
onMounted(async () => {
  try {
    stockList.value = await stockApi.getList()
  } catch {
    // 静默处理
  }
  fetchStockData()
})

watch(() => route.params.code, (newCode) => {
  if (newCode && typeof newCode === 'string') {
    code.value = newCode
    fetchStockData()
  }
})

function handleSearch() {
  if (code.value.trim()) {
    fetchStockData()
  }
}

// 选中的日期在数据中的索引
const selectedDayInfo = computed(() => {
  if (!selectedDate.value || dailyData.value.length === 0) return null
  return dailyData.value.find(d => d.date === selectedDate.value) ?? null
})
</script>

<template>
  <div class="stock-view">
    <!-- 页面标题 -->
    <div class="page-header">
      <h1 class="page-title">股票分析</h1>
      <p class="page-desc">奇门遁甲视角 · 洞察市场趋势</p>
    </div>

    <!-- 搜索栏 -->
    <div class="search-bar">
      <input
        v-model="code"
        type="text"
        class="search-input"
        placeholder="输入股票代码，如 000001"
        @keyup.enter="handleSearch"
      />
      <button class="btn-search" @click="handleSearch" :disabled="loading">
        {{ loading ? '查询中...' : '查询' }}
      </button>
    </div>

    <!-- 股票快捷列表 -->
    <div v-if="stockList.length" class="stock-tags">
      <span
        v-for="s in stockList.slice(0, 10)"
        :key="s.code"
        :class="['stock-tag', { active: code === s.code }]"
        @click="code = s.code; handleSearch()"
      >
        {{ s.name }}({{ s.code }})
      </span>
    </div>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-state">
      <div class="spinner" />
      <p>正在获取数据...</p>
    </div>

    <!-- 错误提示 -->
    <div v-else-if="error" class="error-card">
      <span class="error-icon">&#9888;</span>
      {{ error }}
    </div>

    <!-- 主内容区 -->
    <div v-else-if="dailyData.length" class="main-content">
      <!-- 上方: K线图 + 排盘 -->
      <div class="chart-and-pan">
        <!-- 左侧 K线图 (65%) -->
        <div class="chart-section">
          <StockChart
            :data="dailyData"
            :annotations="annotations"
            @select-date="handleSelectDate"
          />
        </div>

        <!-- 右侧排盘信息 (35%) -->
        <div class="pan-section">
          <div class="pan-header-bar">
            <h3 class="pan-title">
              {{ selectedDate ? selectedDate + ' 排盘' : '点击K线查看排盘' }}
            </h3>
          </div>

          <!-- 选中日期信息 -->
          <div v-if="selectedDayInfo" class="day-info-card">
            <div class="day-info-row">
              <span class="day-label">开盘</span>
              <span class="day-value">{{ selectedDayInfo.open.toFixed(2) }}</span>
            </div>
            <div class="day-info-row">
              <span class="day-label">收盘</span>
              <span :class="['day-value', selectedDayInfo.change_pct >= 0 ? 'text-up' : 'text-down']">
                {{ selectedDayInfo.close.toFixed(2) }}
              </span>
            </div>
            <div class="day-info-row">
              <span class="day-label">涨跌幅</span>
              <span :class="['day-value', selectedDayInfo.change_pct >= 0 ? 'text-up' : 'text-down']">
                {{ selectedDayInfo.change_pct >= 0 ? '+' : '' }}{{ selectedDayInfo.change_pct.toFixed(2) }}%
              </span>
            </div>
            <div class="day-info-row">
              <span class="day-label">成交量</span>
              <span class="day-value">{{ (selectedDayInfo.volume / 10000).toFixed(0) }}万</span>
            </div>
          </div>

          <!-- 排盘加载 -->
          <div v-if="panLoading" class="pan-loading">
            <div class="spinner-sm" />
            <span>排盘中...</span>
          </div>

          <!-- 九宫格排盘 -->
          <div v-else-if="selectedPan" class="pan-content">
            <JiuGong :pan-data="selectedPan" />
          </div>

          <!-- 未选择日期 -->
          <div v-else class="pan-empty">
            <div class="pan-empty-icon">&#9775;</div>
            <p>点击左侧 K 线图上的某个交易日</p>
            <p class="pan-empty-hint">查看当日奇门遁甲排盘</p>
          </div>
        </div>
      </div>

      <!-- 底部: 格局统计汇总 -->
      <div v-if="summaryStats" class="summary-section">
        <h3 class="section-title">格局统计汇总</h3>
        <div class="summary-grid">
          <StatsCard
            title="总交易日"
            :value="summaryStats.totalDays"
            subtitle="统计区间"
            icon="&#9783;"
          />
          <StatsCard
            title="上涨日"
            :value="summaryStats.upDays"
            :subtitle="'占比 ' + ((summaryStats.upDays / summaryStats.totalDays) * 100).toFixed(1) + '%'"
            icon="&#9650;"
            trend="up"
          />
          <StatsCard
            title="下跌日"
            :value="summaryStats.downDays"
            :subtitle="'占比 ' + ((summaryStats.downDays / summaryStats.totalDays) * 100).toFixed(1) + '%'"
            icon="&#9660;"
            trend="down"
          />
          <StatsCard
            title="平均涨跌幅"
            :value="(summaryStats.avgChange >= 0 ? '+' : '') + summaryStats.avgChange.toFixed(4) + '%'"
            :subtitle="summaryStats.avgChange >= 0 ? '区间偏多' : '区间偏空'"
            icon="&#9670;"
            :trend="summaryStats.avgChange >= 0 ? 'up' : 'down'"
          />
        </div>

        <!-- 标注列表 -->
        <div v-if="annotations.length" class="annotation-list">
          <h4 class="annotation-title">格局变化标注</h4>
          <div class="annotation-items">
            <div
              v-for="(ann, idx) in annotations"
              :key="idx"
              class="annotation-item"
              @click="handleSelectDate(ann.date)"
            >
              <span class="ann-dot" :style="{ background: ann.color }" />
              <span class="ann-date">{{ ann.date }}</span>
              <span class="ann-label" :style="{ color: ann.color }">{{ ann.label }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 空状态 -->
    <div v-else class="empty-state">
      <div class="empty-icon">&#9783;</div>
      <p>输入股票代码查看行情数据</p>
      <p class="empty-hint">默认加载上证指数近1年数据</p>
    </div>
  </div>
</template>

<style scoped>
.stock-view {
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 24px;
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

/* 搜索栏 */
.search-bar {
  display: flex;
  gap: 12px;
  max-width: 500px;
  margin-bottom: 16px;
}

.search-input {
  flex: 1;
  padding: 9px 16px;
  background: var(--bg-input);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  color: var(--text-primary);
  font-size: 14px;
  outline: none;
  transition: border-color 0.2s;
}

.search-input:focus {
  border-color: var(--gold);
}

.btn-search {
  padding: 9px 24px;
  background: linear-gradient(135deg, #8B0000, #a02020);
  color: #fff;
  border: none;
  border-radius: var(--radius-sm);
  font-size: 14px;
  cursor: pointer;
  white-space: nowrap;
  transition: var(--transition-normal);
}

.btn-search:hover:not(:disabled) {
  opacity: 0.9;
  transform: translateY(-1px);
}

.btn-search:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* 股票快捷标签 */
.stock-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 24px;
}

.stock-tag {
  padding: 4px 12px;
  background: var(--gold-light);
  border: 1px solid rgba(212, 175, 55, 0.2);
  border-radius: 20px;
  color: var(--gold);
  font-size: 13px;
  cursor: pointer;
  transition: var(--transition-normal);
}

.stock-tag:hover {
  background: rgba(212, 175, 55, 0.2);
}

.stock-tag.active {
  background: rgba(212, 175, 55, 0.25);
  border-color: var(--gold);
}

/* 加载 / 错误 */
.loading-state {
  text-align: center;
  padding: 48px;
  color: var(--text-secondary);
}

.spinner {
  width: 36px;
  height: 36px;
  border: 3px solid rgba(212, 175, 55, 0.2);
  border-top-color: var(--gold);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin: 0 auto 16px;
}

.spinner-sm {
  width: 20px;
  height: 20px;
  border: 2px solid rgba(212, 175, 55, 0.2);
  border-top-color: var(--gold);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  display: inline-block;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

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
}

.error-icon {
  font-size: 18px;
}

/* 主内容: K线 + 排盘 */
.chart-and-pan {
  display: flex;
  gap: 20px;
  margin-bottom: 24px;
}

.chart-section {
  flex: 0 0 65%;
  max-width: 65%;
}

.pan-section {
  flex: 0 0 calc(35% - 20px);
  max-width: calc(35% - 20px);
  display: flex;
  flex-direction: column;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  overflow: hidden;
}

.pan-header-bar {
  padding: 12px 16px;
  border-bottom: 1px solid var(--border-color);
  background: rgba(212, 175, 55, 0.05);
}

.pan-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--gold);
  margin: 0;
}

/* 选中日期信息 */
.day-info-card {
  padding: 12px 16px;
  border-bottom: 1px solid var(--border-color);
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.day-info-row {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.day-label {
  font-size: 11px;
  color: var(--text-muted);
}

.day-value {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.text-up {
  color: var(--green) !important;
}

.text-down {
  color: var(--red) !important;
}

/* 排盘加载 */
.pan-loading {
  display: flex;
  align-items: center;
  gap: 8px;
  justify-content: center;
  padding: 40px;
  color: var(--text-secondary);
  font-size: 13px;
}

/* 排盘内容 */
.pan-content {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
}

/* 排盘空状态 */
.pan-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  flex: 1;
  padding: 40px 20px;
  color: var(--text-muted);
  text-align: center;
}

.pan-empty-icon {
  font-size: 40px;
  color: var(--gold);
  opacity: 0.25;
  margin-bottom: 12px;
}

.pan-empty-hint {
  font-size: 12px;
  opacity: 0.7;
  margin-top: 6px;
}

/* 底部统计 */
.summary-section {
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

.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

/* 标注列表 */
.annotation-list {
  margin-top: 20px;
}

.annotation-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--gold);
  margin: 0 0 12px;
}

.annotation-items {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.annotation-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: var(--transition-normal);
  font-size: 13px;
}

.annotation-item:hover {
  border-color: var(--gold);
  background: var(--gold-light);
}

.ann-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.ann-date {
  color: var(--text-secondary);
}

.ann-label {
  font-weight: 600;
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
  margin-top: 8px;
  opacity: 0.7;
}

/* 响应式 */
@media (max-width: 1024px) {
  .chart-and-pan {
    flex-direction: column;
  }

  .chart-section,
  .pan-section {
    flex: 1 1 auto;
    max-width: 100%;
  }

  .summary-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 480px) {
  .summary-grid {
    grid-template-columns: 1fr;
  }

  .day-info-card {
    grid-template-columns: 1fr;
  }
}
</style>

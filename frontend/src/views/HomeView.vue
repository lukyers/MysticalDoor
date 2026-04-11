<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { usePanStore } from '../stores/pan'
import JiuGong from '../components/JiuGong.vue'
import PatternList from '../components/PatternList.vue'
import type { QmdjPanData, QmdjPattern } from '../api'

const panStore = usePanStore()

// 时辰映射表: 地支 -> 小时范围
const shiChenMap: { label: string; hours: number[] }[] = [
  { label: '子时 (23-1)',  hours: [23, 0] },
  { label: '丑时 (1-3)',   hours: [1, 2] },
  { label: '寅时 (3-5)',   hours: [3, 4] },
  { label: '卯时 (5-7)',   hours: [5, 6] },
  { label: '辰时 (7-9)',   hours: [7, 8] },
  { label: '巳时 (9-11)',  hours: [9, 10] },
  { label: '午时 (11-13)', hours: [11, 12] },
  { label: '未时 (13-15)', hours: [13, 14] },
  { label: '申时 (15-17)', hours: [15, 16] },
  { label: '酉时 (17-19)', hours: [17, 18] },
  { label: '戌时 (19-21)', hours: [19, 20] },
  { label: '亥时 (21-23)', hours: [21, 22] },
]

// 日期选择: 默认今天
const selectedDate = ref('')
// 时辰选择: 默认当前时辰索引
const selectedShiChen = ref(0)

// 高亮的宫位
const highlightPalace = ref<number | null>(null)
// 选中的格局名称
const activePatternName = ref<string | null>(null)

// 格式化日期为 YYYY-MM-DD
function formatDate(d: Date): string {
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

// 获取当前时辰索引
function getCurrentShiChenIndex(): number {
  const hour = new Date().getHours()
  for (let i = 0; i < shiChenMap.length; i++) {
    if (shiChenMap[i].hours.includes(hour)) return i
  }
  return 6 // 默认午时
}

// 获取选中时辰的代表小时
function getSelectedHour(): number {
  return shiChenMap[selectedShiChen.value].hours[0]
}

// 加载排盘数据
async function loadPan() {
  const date = selectedDate.value || formatDate(new Date())
  const hour = getSelectedHour()

  try {
    await panStore.fetchQmdjPan(date, hour)
    highlightPalace.value = null
    activePatternName.value = null
  } catch {
    // API 失败时加载演示数据
    if (!panStore.qmdjPan) {
      panStore.qmdjPan = getDemoData()
    }
  }
}

// 当选中格局时
function onSelectPattern(pattern: QmdjPattern) {
  activePatternName.value = pattern.name
  highlightPalace.value = pattern.palace
}

// 当选中宫位时
function onSelectPalace(palace: number) {
  highlightPalace.value = palace
}

// 盘面信息摘要
const panSummary = computed(() => {
  const d = panStore.qmdjPan
  if (!d) return null
  return {
    juInfo: `${d.ju_type} ${d.ju_number}局`,
    jieqi: d.jieqi,
    yuan: `${d.yuan}元`,
    zhiFu: d.zhi_fu,
    zhiShi: d.zhi_shi,
  }
})

// 演示数据 (API 未就绪时使用)
function getDemoData(): QmdjPanData {
  return {
    ju_type: '阳遁',
    ju_number: 3,
    zhi_fu: '天冲',
    zhi_shi: '伤门',
    jieqi: '清明',
    yuan: '上',
    si_zhu: {
      year_pillar: { stem: '甲', branch: '辰' },
      month_pillar: { stem: '戊', branch: '辰' },
      day_pillar: { stem: '丙', branch: '寅' },
      hour_pillar: { stem: '壬', branch: '辰' },
    },
    palaces: {
      1: { position: 1, heaven_stem: '庚', earth_stem: '丙', door: '休', star: '天蓬', deity: '值符', gua_name: '坎' },
      2: { position: 2, heaven_stem: '丙', earth_stem: '戊', door: '死', star: '天芮', deity: '螣蛇', gua_name: '坤' },
      3: { position: 3, heaven_stem: '戊', earth_stem: '乙', door: '伤', star: '天冲', deity: '太阴', gua_name: '震' },
      4: { position: 4, heaven_stem: '乙', earth_stem: '丁', door: '杜', star: '天辅', deity: '六合', gua_name: '巽' },
      6: { position: 6, heaven_stem: '辛', earth_stem: '壬', door: '开', star: '天心', deity: '白虎', gua_name: '乾' },
      7: { position: 7, heaven_stem: '壬', earth_stem: '庚', door: '惊', star: '天柱', deity: '玄武', gua_name: '兑' },
      8: { position: 8, heaven_stem: '丁', earth_stem: '辛', door: '生', star: '天任', deity: '九地', gua_name: '艮' },
      9: { position: 9, heaven_stem: '癸', earth_stem: '癸', door: '景', star: '天英', deity: '九天', gua_name: '离' },
    },
    patterns: [
      { name: '庚加丙', pattern_type: '凶', palace: 1, description: '太白入荧，贼必来，为客不利，凡事多阻' },
      { name: '乙奇得使', pattern_type: '吉', palace: 4, description: '乙奇得使，谋为吉庆，百事皆通' },
      { name: '开门见天心', pattern_type: '吉', palace: 6, description: '开门逢天心星，主事业通达，贵人相助' },
      { name: '癸加癸', pattern_type: '凶', palace: 9, description: '天网四张，行人失伴，病讼皆伤' },
    ],
  }
}

onMounted(() => {
  selectedDate.value = formatDate(new Date())
  selectedShiChen.value = getCurrentShiChenIndex()
  loadPan()
})
</script>

<template>
  <div class="home-view">
    <!-- 顶部控制栏 -->
    <header class="control-bar">
      <h1 class="page-title">奇门遁甲排盘</h1>
      <p class="page-desc">天时地利 · 趋吉避凶</p>
      <div class="controls">
        <div class="control-item">
          <label class="control-label">日期</label>
          <input
            v-model="selectedDate"
            type="date"
            class="control-input"
          />
        </div>
        <div class="control-item">
          <label class="control-label">时辰</label>
          <select v-model="selectedShiChen" class="control-input control-select">
            <option v-for="(sc, i) in shiChenMap" :key="i" :value="i">
              {{ sc.label }}
            </option>
          </select>
        </div>
        <button class="btn-pan" :disabled="panStore.isLoading" @click="loadPan">
          <span v-if="panStore.isLoading" class="loading-spinner"></span>
          <span v-else>排盘</span>
        </button>
      </div>
    </header>

    <!-- 错误提示 -->
    <div v-if="panStore.error" class="error-bar">
      <span>{{ panStore.error }}</span>
      <span class="error-hint">（已加载演示数据）</span>
    </div>

    <!-- 加载状态 -->
    <div v-if="panStore.isLoading && !panStore.qmdjPan" class="loading-mask">
      <div class="loading-content">
        <div class="loading-spinner large"></div>
        <p class="loading-text">正在排盘...</p>
      </div>
    </div>

    <!-- 主体内容 -->
    <div v-if="panStore.qmdjPan" class="main-content">
      <!-- 左侧: 九宫格盘面 -->
      <div class="left-panel">
        <JiuGong
          :pan-data="panStore.qmdjPan"
          :highlight-palace="highlightPalace"
          @select-palace="onSelectPalace"
          @select-pattern="onSelectPattern"
        />
      </div>

      <!-- 右侧: 信息面板 -->
      <div class="right-panel">
        <!-- 盘面信息卡片 -->
        <div v-if="panSummary" class="info-card">
          <div class="card-title">盘面信息</div>
          <div class="info-grid">
            <div class="info-row">
              <span class="info-label">局数</span>
              <span class="info-value highlight">{{ panSummary.juInfo }}</span>
            </div>
            <div class="info-row">
              <span class="info-label">节气</span>
              <span class="info-value">{{ panSummary.jieqi }}</span>
            </div>
            <div class="info-row">
              <span class="info-label">元</span>
              <span class="info-value">{{ panSummary.yuan }}</span>
            </div>
            <div class="info-row">
              <span class="info-label">值符</span>
              <span class="info-value gold">{{ panSummary.zhiFu }}</span>
            </div>
            <div class="info-row">
              <span class="info-label">值使</span>
              <span class="info-value gold">{{ panSummary.zhiShi }}</span>
            </div>
          </div>
        </div>

        <!-- 格局列表 -->
        <div class="pattern-card">
          <div class="card-title">格局分析</div>
          <PatternList
            :patterns="panStore.qmdjPan.patterns"
            :active-pattern="activePatternName"
            @select-pattern="onSelectPattern"
          />
        </div>
      </div>
    </div>

    <!-- 空状态 -->
    <div v-if="!panStore.qmdjPan && !panStore.isLoading" class="empty-state">
      <p>选择时间后点击「排盘」查看盘面</p>
    </div>
  </div>
</template>

<style scoped>
.home-view {
  max-width: 1200px;
  margin: 0 auto;
}

/* 顶部控制栏 */
.control-bar {
  text-align: center;
  margin-bottom: 28px;
}

.page-title {
  font-size: 28px;
  color: var(--gold, #D4AF37);
  margin: 0 0 6px;
  font-weight: 600;
  letter-spacing: 4px;
  text-shadow: 0 0 20px rgba(212, 175, 55, 0.2);
}

.page-desc {
  color: var(--text-secondary, #8a8a9a);
  margin: 0 0 20px;
  font-size: 14px;
  letter-spacing: 2px;
}

.controls {
  display: flex;
  align-items: flex-end;
  justify-content: center;
  gap: 16px;
  flex-wrap: wrap;
  padding: 20px;
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(212, 175, 55, 0.12);
  border-radius: 10px;
}

.control-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.control-label {
  font-size: 12px;
  color: var(--text-secondary, #8a8a9a);
  letter-spacing: 1px;
}

.control-input {
  padding: 8px 12px;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(212, 175, 55, 0.2);
  border-radius: 6px;
  color: var(--text-primary, #e0e0e0);
  font-size: 14px;
  font-family: inherit;
  outline: none;
  transition: border-color 0.2s;
}

.control-input:focus {
  border-color: var(--gold, #D4AF37);
}

.control-select {
  min-width: 140px;
}

.btn-pan {
  padding: 8px 24px;
  background: linear-gradient(135deg, #D4AF37, #a08020);
  border: none;
  border-radius: 6px;
  color: #1a1a2e;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
  font-family: inherit;
  display: flex;
  align-items: center;
  gap: 6px;
  min-height: 38px;
}

.btn-pan:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(212, 175, 55, 0.3);
}

.btn-pan:disabled {
  opacity: 0.6;
  cursor: not-allowed;
  transform: none;
}

/* 加载状态 */
.loading-mask {
  text-align: center;
  padding: 60px 20px;
}

.loading-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
}

.loading-spinner {
  display: inline-block;
  width: 18px;
  height: 18px;
  border: 2px solid rgba(212, 175, 55, 0.3);
  border-top-color: #D4AF37;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

.loading-spinner.large {
  width: 36px;
  height: 36px;
  border-width: 3px;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.loading-text {
  color: var(--text-secondary, #8a8a9a);
  font-size: 14px;
}

/* 错误提示 */
.error-bar {
  max-width: 1100px;
  margin: 0 auto 16px;
  padding: 10px 16px;
  background: rgba(255, 68, 68, 0.08);
  border: 1px solid rgba(255, 68, 68, 0.2);
  border-radius: 6px;
  color: #ff8888;
  font-size: 13px;
  text-align: center;
}

.error-hint {
  color: var(--text-secondary, #8a8a9a);
  margin-left: 8px;
}

/* 主体内容 */
.main-content {
  display: flex;
  gap: 28px;
  align-items: flex-start;
}

.left-panel {
  flex: 7;
  min-width: 0;
}

.right-panel {
  flex: 3;
  min-width: 280px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 信息卡片 */
.info-card {
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(212, 175, 55, 0.12);
  border-radius: 8px;
  overflow: hidden;
}

.card-title {
  padding: 12px 16px;
  font-size: 14px;
  font-weight: 600;
  color: var(--gold, #D4AF37);
  border-bottom: 1px solid rgba(212, 175, 55, 0.1);
  background: rgba(212, 175, 55, 0.04);
}

.info-grid {
  padding: 12px 16px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.info-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.info-label {
  font-size: 13px;
  color: var(--text-secondary, #8a8a9a);
}

.info-value {
  font-size: 14px;
  color: var(--text-primary, #e0e0e0);
}

.info-value.highlight {
  color: var(--gold, #D4AF37);
  font-weight: 600;
}

.info-value.gold {
  color: var(--gold, #D4AF37);
}

/* 格局卡片 */
.pattern-card {
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(212, 175, 55, 0.12);
  border-radius: 8px;
  overflow: hidden;
}

/* 空状态 */
.empty-state {
  text-align: center;
  padding: 60px 24px;
  color: var(--text-secondary, #8a8a9a);
}

/* 响应式布局 */
@media (max-width: 768px) {
  .page-title {
    font-size: 22px;
    letter-spacing: 2px;
  }

  .controls {
    gap: 10px;
    padding: 14px;
  }

  .main-content {
    flex-direction: column;
  }

  .left-panel,
  .right-panel {
    flex: none;
    width: 100%;
  }

  .right-panel {
    min-width: auto;
  }
}
</style>

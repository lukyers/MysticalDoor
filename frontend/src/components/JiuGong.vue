<script setup lang="ts">
import { computed } from 'vue'
import type { QmdjPanData, QmdjPattern } from '../api'

const props = defineProps<{
  panData: QmdjPanData
  highlightPalace?: number | null
}>()

const emit = defineEmits<{
  (e: 'select-palace', palace: number): void
  (e: 'select-pattern', pattern: QmdjPattern): void
}>()

// 后天八卦九宫布局: 行列映射
// 巽4  离9  坤2
// 震3  中5  兑7
// 艮8  坎1  乾6
const gridLayout: number[][] = [
  [4, 9, 2],
  [3, 5, 7],
  [8, 1, 6],
]

// 宫位到卦名/方位的映射
const palaceInfo: Record<number, { gua: string; direction: string }> = {
  1: { gua: '坎', direction: '北' },
  2: { gua: '坤', direction: '西南' },
  3: { gua: '震', direction: '东' },
  4: { gua: '巽', direction: '东南' },
  5: { gua: '中', direction: '中' },
  6: { gua: '乾', direction: '西北' },
  7: { gua: '兑', direction: '西' },
  8: { gua: '艮', direction: '东北' },
  9: { gua: '离', direction: '南' },
}

// 吉门列表
const luckyDoors = ['休', '生', '开']
// 凶门列表
const unluckyDoors = ['死', '惊', '伤']

// 计算每个宫位的格局信息
function getPatternsForPalace(palaceNum: number): QmdjPattern[] {
  return props.panData.patterns.filter((p) => p.palace === palaceNum)
}

// 判断宫位是否有吉格
function hasLuckyPattern(palaceNum: number): boolean {
  return getPatternsForPalace(palaceNum).some((p) => p.pattern_type === '吉')
}

// 判断宫位是否有凶格
function hasUnluckyPattern(palaceNum: number): boolean {
  return getPatternsForPalace(palaceNum).some((p) => p.pattern_type === '凶')
}

// 获取八门颜色类名
function getDoorClass(door: string): string {
  if (luckyDoors.includes(door)) return 'door-lucky'
  if (unluckyDoors.includes(door)) return 'door-unlucky'
  return 'door-neutral'
}

// 获取宫格边框样式类名
function getPalaceClass(palaceNum: number): Record<string, boolean> {
  return {
    palace: true,
    'palace-center': palaceNum === 5,
    'palace-lucky': hasLuckyPattern(palaceNum) && !hasUnluckyPattern(palaceNum),
    'palace-unlucky': hasUnluckyPattern(palaceNum) && !hasLuckyPattern(palaceNum),
    'palace-mixed': hasLuckyPattern(palaceNum) && hasUnluckyPattern(palaceNum),
    'palace-highlight': props.highlightPalace === palaceNum,
  }
}

// 将 string key palaces 转为 number key
const palaces = computed(() => {
  const result: Record<number, import('../api').PalaceData> = {}
  for (const [key, val] of Object.entries(props.panData.palaces)) {
    result[Number(key)] = val
  }
  return result
})
function formatPillar(pillar?: { stem: string; branch: string }): string {
  if (!pillar) return ''
  return `${pillar.stem}${pillar.branch}`
}

const siZhuDisplay = computed(() => {
  if (!props.panData.si_zhu) return null
  const sz = props.panData.si_zhu
  return {
    year: formatPillar(sz.year),
    month: formatPillar(sz.month),
    day: formatPillar(sz.day),
    hour: formatPillar(sz.hour),
  }
})
</script>

<template>
  <div class="jiugong-container">
    <!-- 标题区域 -->
    <div class="pan-header">
      <div class="pan-title">
        <span class="ju-type">{{ panData.ju_type }}</span>
        <span class="ju-number">{{ panData.ju_number }}</span>
        <span class="ju-label">局</span>
      </div>
      <div class="pan-meta">
        <span class="meta-item">节气: {{ panData.jieqi }}</span>
        <span class="meta-item">{{ panData.yuan }}元</span>
      </div>
    </div>

    <!-- 四柱显示 -->
    <div v-if="siZhuDisplay" class="sizhu-bar">
      <div class="sizhu-item">
        <span class="sizhu-label">年柱</span>
        <span class="sizhu-value">{{ siZhuDisplay.year }}</span>
      </div>
      <div class="sizhu-item">
        <span class="sizhu-label">月柱</span>
        <span class="sizhu-value">{{ siZhuDisplay.month }}</span>
      </div>
      <div class="sizhu-item">
        <span class="sizhu-label">日柱</span>
        <span class="sizhu-value">{{ siZhuDisplay.day }}</span>
      </div>
      <div class="sizhu-item">
        <span class="sizhu-label">时柱</span>
        <span class="sizhu-value">{{ siZhuDisplay.hour }}</span>
      </div>
    </div>

    <!-- 九宫格主体 -->
    <div class="grid-wrapper">
      <div class="grid">
        <template v-for="(row, ri) in gridLayout" :key="ri">
          <div
            v-for="palaceNum in row"
            :key="palaceNum"
            :class="getPalaceClass(palaceNum)"
            @click="emit('select-palace', palaceNum)"
          >
            <!-- 普通1-9宫 -->
            <template v-if="palaceNum !== 5 && palaces[palaceNum]">
              <div class="palace-inner">
                <!-- 卦名和方位 -->
                <div class="palace-header">
                  <span class="gua-label">{{ palaceInfo[palaceNum].gua }}</span>
                  <span class="palace-num">{{ palaceNum }}宫</span>
                </div>

                <!-- 八神 -->
                <div class="deity-row">
                  <span class="deity-text">{{ palaces[palaceNum].deity }}</span>
                </div>

                <!-- 天盘天干 -->
                <div class="heaven-stem-row">
                  <span class="heaven-stem">{{ palaces[palaceNum].heaven_stem }}</span>
                </div>

                <!-- 九星 -->
                <div class="star-row">
                  <span class="star-text">{{ palaces[palaceNum].star }}</span>
                </div>

                <!-- 地盘天干 -->
                <div class="earth-stem-row">
                  <span class="earth-stem">{{ palaces[palaceNum].earth_stem }}</span>
                </div>

                <!-- 八门 -->
                <div class="door-row">
                  <span :class="['door-text', getDoorClass(palaces[palaceNum].door)]">
                    {{ palaces[palaceNum].door }}门
                  </span>
                </div>

                <!-- 格局标记 -->
                <div v-if="getPatternsForPalace(palaceNum).length" class="pattern-tags">
                  <span
                    v-for="(pat, idx) in getPatternsForPalace(palaceNum)"
                    :key="idx"
                    :class="['pattern-tag', pat.pattern_type === '吉' ? 'tag-lucky' : 'tag-unlucky']"
                    :title="pat.description"
                    @click.stop="emit('select-pattern', pat)"
                  >
                    {{ pat.name }}
                  </span>
                </div>
              </div>
            </template>

            <!-- 中5宫特殊显示 -->
            <template v-else>
              <div class="palace-inner palace-center-inner">
                <div class="center-title">中五宫</div>
                <div class="center-info">
                  <div class="center-row">
                    <span class="center-label">值符</span>
                    <span class="center-value zhi-fu">{{ panData.zhi_fu }}</span>
                  </div>
                  <div class="center-row">
                    <span class="center-label">值使</span>
                    <span class="center-value zhi-shi">{{ panData.zhi_shi }}</span>
                  </div>
                </div>
              </div>
            </template>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>

<style scoped>
.jiugong-container {
  width: 100%;
  max-width: 600px;
  margin: 0 auto;
  font-family: 'PingFang SC', 'Microsoft YaHei', 'Noto Sans SC', sans-serif;
  color: #e0d8c8;
}

/* 标题区域 */
.pan-header {
  text-align: center;
  margin-bottom: 12px;
}

.pan-title {
  display: flex;
  align-items: baseline;
  justify-content: center;
  gap: 8px;
}

.ju-type {
  font-size: 18px;
  color: #D4AF37;
}

.ju-number {
  font-size: 32px;
  font-weight: 700;
  color: #D4AF37;
  text-shadow: 0 0 10px rgba(212, 175, 55, 0.4);
}

.ju-label {
  font-size: 18px;
  color: #D4AF37;
}

.pan-meta {
  display: flex;
  justify-content: center;
  gap: 16px;
  margin-top: 4px;
  font-size: 13px;
  color: #9a8e7a;
}

.meta-item {
  padding: 2px 8px;
  border: 1px solid #3a3525;
  border-radius: 3px;
}

/* 四柱显示 */
.sizhu-bar {
  display: flex;
  justify-content: center;
  gap: 12px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}

.sizhu-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 4px 12px;
  background: rgba(212, 175, 55, 0.06);
  border: 1px solid #3a3525;
  border-radius: 4px;
}

.sizhu-label {
  font-size: 11px;
  color: #7a6e5a;
  margin-bottom: 2px;
}

.sizhu-value {
  font-size: 16px;
  font-weight: 600;
  color: #D4AF37;
  letter-spacing: 2px;
}

/* 九宫格 */
.grid-wrapper {
  width: 100%;
}

.grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  grid-template-rows: repeat(3, 1fr);
  gap: 2px;
  background: #D4AF37;
  border: 2px solid #D4AF37;
  border-radius: 4px;
  overflow: hidden;
}

/* 单个宫格 */
.palace {
  background: #1a1a2e;
  cursor: pointer;
  transition: all 0.25s ease;
  position: relative;
  min-height: 160px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.palace:hover {
  transform: scale(1.03);
  z-index: 2;
  box-shadow: 0 0 20px rgba(212, 175, 55, 0.3);
}

/* 中5宫 */
.palace-center {
  background: #1e1a2e;
}

/* 吉格宫位边框 */
.palace-lucky {
  box-shadow: inset 0 0 15px rgba(0, 255, 136, 0.15);
  border: 1px solid rgba(0, 255, 136, 0.3);
}

.palace-lucky:hover {
  box-shadow: 0 0 20px rgba(0, 255, 136, 0.3);
}

/* 凶格宫位边框 */
.palace-unlucky {
  box-shadow: inset 0 0 15px rgba(255, 68, 68, 0.15);
  border: 1px solid rgba(255, 68, 68, 0.3);
}

.palace-unlucky:hover {
  box-shadow: 0 0 20px rgba(255, 68, 68, 0.3);
}

/* 吉凶混合 */
.palace-mixed {
  box-shadow: inset 0 0 15px rgba(212, 175, 55, 0.2);
  border: 1px solid rgba(212, 175, 55, 0.4);
}

/* 高亮选中宫位 */
.palace-highlight {
  animation: pulse-highlight 1.5s ease-in-out infinite;
}

@keyframes pulse-highlight {
  0%, 100% {
    box-shadow: inset 0 0 20px rgba(212, 175, 55, 0.3);
  }
  50% {
    box-shadow: inset 0 0 30px rgba(212, 175, 55, 0.6);
  }
}

/* 宫格内容 */
.palace-inner {
  width: 100%;
  padding: 10px 8px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.palace-header {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 2px;
}

.gua-label {
  font-size: 14px;
  font-weight: 600;
  color: #8a7e6a;
}

.palace-num {
  font-size: 11px;
  color: #5a5245;
}

/* 八神 */
.deity-row {
  font-size: 12px;
  color: #7a8a6a;
  text-align: center;
}

.deity-text {
  padding: 1px 6px;
  background: rgba(100, 140, 80, 0.15);
  border-radius: 2px;
}

/* 天盘天干 */
.heaven-stem-row {
  text-align: center;
}

.heaven-stem {
  font-size: 26px;
  font-weight: 700;
  color: #D4AF37;
  text-shadow: 0 0 8px rgba(212, 175, 55, 0.4);
  letter-spacing: 4px;
}

/* 九星 */
.star-row {
  font-size: 12px;
  color: #6a8aaa;
  text-align: center;
}

.star-text {
  padding: 1px 6px;
  background: rgba(80, 130, 180, 0.12);
  border-radius: 2px;
}

/* 地盘天干 */
.earth-stem-row {
  text-align: center;
}

.earth-stem {
  font-size: 18px;
  color: #8a8278;
  letter-spacing: 2px;
}

/* 八门 */
.door-row {
  text-align: center;
}

.door-text {
  font-size: 13px;
  font-weight: 600;
  padding: 1px 8px;
  border-radius: 3px;
  display: inline-block;
}

.door-lucky {
  color: #00ff88;
  background: rgba(0, 255, 136, 0.1);
  border: 1px solid rgba(0, 255, 136, 0.2);
}

.door-unlucky {
  color: #ff4444;
  background: rgba(255, 68, 68, 0.1);
  border: 1px solid rgba(255, 68, 68, 0.2);
}

.door-neutral {
  color: #D4AF37;
  background: rgba(212, 175, 55, 0.1);
  border: 1px solid rgba(212, 175, 55, 0.2);
}

/* 格局标记 */
.pattern-tags {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 3px;
  margin-top: 2px;
}

.pattern-tag {
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 2px;
  cursor: pointer;
  transition: opacity 0.2s;
}

.pattern-tag:hover {
  opacity: 0.8;
}

.tag-lucky {
  color: #00ff88;
  background: rgba(0, 255, 136, 0.15);
  border: 1px solid rgba(0, 255, 136, 0.3);
}

.tag-unlucky {
  color: #ff4444;
  background: rgba(255, 68, 68, 0.15);
  border: 1px solid rgba(255, 68, 68, 0.3);
}

/* 中5宫特殊样式 */
.palace-center-inner {
  justify-content: center;
}

.center-title {
  font-size: 14px;
  color: #D4AF37;
  font-weight: 600;
  margin-bottom: 10px;
}

.center-info {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.center-row {
  display: flex;
  align-items: center;
  gap: 8px;
  justify-content: center;
}

.center-label {
  font-size: 12px;
  color: #7a6e5a;
  min-width: 28px;
}

.center-value {
  font-size: 16px;
  font-weight: 600;
}

.zhi-fu {
  color: #D4AF37;
  text-shadow: 0 0 6px rgba(212, 175, 55, 0.3);
}

.zhi-shi {
  color: #c0a060;
  text-shadow: 0 0 6px rgba(192, 160, 96, 0.3);
}

/* 响应式 */
@media (max-width: 480px) {
  .jiugong-container {
    max-width: 100%;
  }

  .palace {
    min-height: 120px;
  }

  .heaven-stem {
    font-size: 20px;
  }

  .earth-stem {
    font-size: 14px;
  }

  .sizhu-bar {
    gap: 6px;
  }

  .sizhu-item {
    padding: 3px 8px;
  }

  .sizhu-value {
    font-size: 14px;
  }

  .grid {
    gap: 1px;
    border-width: 1px;
  }
}
</style>

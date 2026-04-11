import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { qmdjApi, type PanData, type PatternInfo, type QmdjPanData } from '../api'

export const usePanStore = defineStore('pan', () => {
  // ========== 状态 ==========

  /** 当前盘面数据 (旧接口) */
  const currentPan = ref<PanData | null>(null)

  /** 九宫格盘面数据 (新接口) */
  const qmdjPan = ref<QmdjPanData | null>(null)

  /** 格局列表 */
  const patterns = ref<PatternInfo[]>([])

  /** 加载状态 */
  const loading = ref(false)

  /** 错误信息 */
  const error = ref<string | null>(null)

  // ========== 计算属性 ==========

  /** 四柱信息 */
  const pillars = computed(() => currentPan.value?.pillars ?? null)

  /** 当前格局名称 */
  const patternName = computed(() => currentPan.value?.pattern ?? '')

  /** 是否有盘面数据 */
  const hasPan = computed(() => qmdjPan.value !== null || currentPan.value !== null)

  /** 是否正在加载 */
  const isLoading = computed(() => loading.value)

  // ========== 操作 ==========

  /** 根据指定时间创建盘面 (旧接口) */
  async function createPan(year: number, month: number, day: number, hour: number) {
    loading.value = true
    error.value = null
    try {
      const data = await qmdjApi.createPan(year, month, day, hour)
      currentPan.value = data
      return data
    } catch (err) {
      const msg = err instanceof Error ? err.message : '排盘失败'
      error.value = msg
      throw err
    } finally {
      loading.value = false
    }
  }

  /** 获取当前时间的盘面 (旧接口) */
  async function fetchCurrentPan() {
    loading.value = true
    error.value = null
    try {
      const data = await qmdjApi.getCurrentPan()
      currentPan.value = data
      return data
    } catch (err) {
      const msg = err instanceof Error ? err.message : '获取盘面失败'
      error.value = msg
      throw err
    } finally {
      loading.value = false
    }
  }

  /** 九宫格排盘: 按日期和时辰 (新接口) */
  async function fetchQmdjPan(date: string, hour?: number) {
    loading.value = true
    error.value = null
    try {
      const data = await qmdjApi.fetchQmdjPan(date, hour)
      qmdjPan.value = data
      return data
    } catch (err) {
      const msg = err instanceof Error ? err.message : '排盘失败'
      error.value = msg
      throw err
    } finally {
      loading.value = false
    }
  }

  /** 获取格局列表 */
  async function fetchPatterns() {
    try {
      const data = await qmdjApi.getPatterns()
      patterns.value = data
      return data
    } catch (err) {
      const msg = err instanceof Error ? err.message : '获取格局列表失败'
      error.value = msg
      throw err
    }
  }

  /** 重置状态 */
  function reset() {
    currentPan.value = null
    qmdjPan.value = null
    patterns.value = []
    error.value = null
    loading.value = false
  }

  return {
    // 状态
    currentPan,
    qmdjPan,
    patterns,
    loading,
    error,
    // 计算属性
    pillars,
    patternName,
    hasPan,
    isLoading,
    // 操作
    createPan,
    fetchCurrentPan,
    fetchQmdjPan,
    fetchPatterns,
    reset,
  }
})

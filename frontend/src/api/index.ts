import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

// 请求拦截器
api.interceptors.request.use(
  (config) => {
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器：自动解包 { success, message, data } 结构
api.interceptors.response.use(
  (response) => {
    const d = response.data
    // 如果后端返回了统一包装格式，解包到 data 层
    if (d && typeof d === 'object' && 'success' in d && 'data' in d) {
      return d.data
    }
    return d
  },
  (error) => {
    const message = error.response?.data?.detail || error.message || '请求失败'
    console.error('[API Error]', message)
    return Promise.reject(error)
  }
)

// ========== 类型定义 ==========

/** 四柱信息 */
export interface PillarInfo {
  year: string
  month: string
  day: string
  hour: string
}

/** 盘面数据 */
export interface PanData {
  id: string
  pillars: PillarInfo
  ju: string
  bureau: string
  pattern: string
  grid: Record<string, unknown>
  created_at: string
}

/** 格局信息 */
export interface PatternInfo {
  name: string
  description: string
  type: string
}

/** 股票日线数据 */
export interface StockDaily {
  date: string
  open: number
  high: number
  low: number
  close: number
  volume: number
}

/** 股票基本信息 */
export interface StockInfo {
  code: string
  name: string
  market: string
}

/** 回测结果 */
export interface BacktestResult {
  code: string
  start_date: string
  end_date: string
  total_return: number
  sharpe_ratio: number
  max_drawdown: number
  win_rate: number
  trades: BacktestTrade[]
}

/** 回测交易记录 */
export interface BacktestTrade {
  date: string
  action: 'buy' | 'sell'
  price: number
  reason: string
}

/** 回测报告 */
export interface BacktestReport {
  summary: {
    total_return: number
    annual_return: number
    sharpe_ratio: number
    max_drawdown: number
    win_rate: number
    total_trades: number
  }
  trades: BacktestTrade[]
  equity_curve: { date: string; equity: number }[]
}

/** 统计数据 */
export interface StatsData {
  total_signals: number
  win_rate: number
  avg_return: number
  best_trade: number
  worst_trade: number
}

// ========== 九宫格盘面类型 ==========

/** 四柱中的单柱 */
export interface QmdjPillar {
  stem: string
  branch: string
}

/** 宫位数据 */
export interface PalaceData {
  position: number
  heaven_stem: string
  earth_stem: string
  door: string
  star: string
  deity: string
  gua_name: string
}

/** 格局数据 */
export interface QmdjPattern {
  name: string
  pattern_type: string // '吉' | '凶'
  palace: number
  description: string
}

/** 九宫格盘面完整数据 */
export interface QmdjPanData {
  pan_datetime?: string
  ju_type: string
  ju_number: number
  zhi_fu: string
  zhi_shi: string
  jieqi: string
  yuan: string
  xun_shou?: string
  si_zhu?: {
    year: QmdjPillar
    month: QmdjPillar
    day: QmdjPillar
    hour: QmdjPillar
  }
  palaces: Record<string, PalaceData>  // 后端返回 string key
  patterns: QmdjPattern[]
}

// ========== 排盘 API ==========

export const qmdjApi = {
  /** 根据指定时间创建盘面 */
  createPan: (year: number, month: number, day: number, hour: number) =>
    api.post<unknown, PanData>('/qmdj/pan', { year, month, day, hour }),

  /** 获取当前时间的盘面 */
  getCurrentPan: () =>
    api.get<unknown, PanData>('/qmdj/now'),

  /** 获取格局列表 */
  getPatterns: () =>
    api.get<unknown, PatternInfo[]>('/qmdj/patterns'),

  /** 九宫格排盘: 按日期和时辰 */
  fetchQmdjPan: (date: string, hour?: number) => {
    const d = new Date(date)
    return api.post<unknown, QmdjPanData>('/qmdj/pan', {
      year: d.getFullYear(),
      month: d.getMonth() + 1,
      day: d.getDate(),
      hour: hour ?? 10,
    })
  },
}

// ========== 股票 API ==========

export const stockApi = {
  /** 获取股票日线数据 */
  getDaily: (code: string, start?: string, end?: string) =>
    api.get<unknown, StockDaily[]>('/stock/daily', { params: { code, start, end } }),

  /** 同步股票数据 */
  syncData: (code: string) =>
    api.post<unknown, { message: string }>('/stock/sync', { code }),

  /** 获取股票列表 */
  getList: () =>
    api.get<unknown, StockInfo[]>('/stock/list'),

  /** 获取指数数据 */
  getIndices: () =>
    api.get<unknown, StockInfo[]>('/stock/indices'),
}

// ========== 回测 API ==========

export const analysisApi = {
  /** 运行回测 */
  runBacktest: (code: string, start_date: string, end_date: string) =>
    api.post<unknown, BacktestResult>('/analysis/backtest', { code, start_date, end_date }),

  /** 获取回测报告 */
  getReport: (code: string) =>
    api.get<unknown, BacktestReport>('/analysis/report', { params: { code } }),

  /** 获取统计数据 */
  getStats: (code: string) =>
    api.get<unknown, StatsData>('/analysis/stats', { params: { code } }),
}

export default api

/** 股票日线数据 */
export interface StockDaily {
  date: string
  open: number
  close: number
  high: number
  low: number
  volume: number
  change_pct: number
}

/** K线图标注 */
export interface StockAnnotation {
  date: string
  label: string
  color: string
}

/** K线图组件 Props */
export interface StockChartProps {
  data: StockDaily[]
  annotations?: StockAnnotation[]
}

/** 回测报告数据 */
export interface BacktestReport {
  total_days: number
  up_days: number
  down_days: number
  avg_change: number
  pattern_stats: Record<string, PatternStat>
  significance: Record<string, number>
}

/** 格局统计 */
export interface PatternStat {
  total: number
  up: number
  down: number
  hit_rate: number
  avg_change: number
}

/** 回测面板 Props */
export interface BacktestPanelProps {
  report: BacktestReport
}

/** 统计卡片 Props */
export interface StatsCardProps {
  title: string
  value: string | number
  subtitle?: string
  trend?: 'up' | 'down' | 'neutral'
  icon?: string
}

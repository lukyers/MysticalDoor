<script setup lang="ts">
import { computed } from 'vue'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { CandlestickChart, BarChart, LineChart, ScatterChart } from 'echarts/charts'
import {
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent,
  DataZoomComponent,
  MarkLineComponent,
} from 'echarts/components'
import VChart from 'vue-echarts'
import type { StockDaily, StockAnnotation } from '../types/stock'

use([
  CanvasRenderer,
  CandlestickChart,
  BarChart,
  LineChart,
  ScatterChart,
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent,
  DataZoomComponent,
  MarkLineComponent,
])

const props = withDefaults(defineProps<{
  data: StockDaily[]
  annotations?: StockAnnotation[]
}>(), {
  annotations: () => [],
})

const emit = defineEmits<{
  (e: 'select-date', date: string): void
}>()

const option = computed(() => {
  const dates = props.data.map(d => d.date)
  const ohlc = props.data.map(d => [d.open, d.close, d.low, d.high])
  const volumes = props.data.map(d => d.volume)
  const changes = props.data.map(d => d.change_pct)

  // 标注线
  const markLineData = props.annotations.map(a => ({
    xAxis: a.date,
    label: {
      formatter: a.label,
      color: a.color,
      fontSize: 11,
    },
    lineStyle: {
      color: a.color,
      width: 1,
      type: 'dashed' as const,
      opacity: 0.7,
    },
  }))

  return {
    backgroundColor: 'transparent',
    animation: true,
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
      backgroundColor: 'rgba(22, 33, 62, 0.95)',
      borderColor: 'rgba(212, 175, 55, 0.3)',
      textStyle: { color: '#e0e0e0', fontSize: 13 },
      formatter: (params: any[]) => {
        const idx = params[0]?.dataIndex ?? 0
        const item = props.data[idx]
        if (!item) return ''
        const changeColor = item.change_pct >= 0 ? '#00ff88' : '#c0392b'
        const changeSign = item.change_pct >= 0 ? '+' : ''
        return `
          <div style="font-weight:600;margin-bottom:6px;color:#D4AF37">${item.date}</div>
          <div>开盘: <span style="color:#e0e0e0">${item.open.toFixed(2)}</span></div>
          <div>收盘: <span style="color:#e0e0e0">${item.close.toFixed(2)}</span></div>
          <div>最高: <span style="color:#e0e0e0">${item.high.toFixed(2)}</span></div>
          <div>最低: <span style="color:#e0e0e0">${item.low.toFixed(2)}</span></div>
          <div>成交量: <span style="color:#e0e0e0">${(item.volume / 10000).toFixed(0)}万</span></div>
          <div>涨跌幅: <span style="color:${changeColor};font-weight:600">${changeSign}${item.change_pct.toFixed(2)}%</span></div>
        `
      },
    },
    axisPointer: {
      link: [{ xAxisIndex: 'all' }],
      label: {
        backgroundColor: '#D4AF37',
        color: '#1a1a2e',
      },
    },
    legend: {
      data: ['K线', '成交量'],
      top: 0,
      textStyle: { color: '#a0a0b8' },
    },
    grid: [
      {
        left: '8%',
        right: '4%',
        top: '8%',
        height: '55%',
      },
      {
        left: '8%',
        right: '4%',
        top: '70%',
        height: '18%',
      },
    ],
    xAxis: [
      {
        type: 'category',
        data: dates,
        boundaryGap: true,
        axisLine: { lineStyle: { color: '#2a2a45' } },
        axisLabel: { color: '#6b6b80', fontSize: 11 },
        splitLine: { show: false },
        axisTick: { show: false },
      },
      {
        type: 'category',
        gridIndex: 1,
        data: dates,
        boundaryGap: true,
        axisLine: { lineStyle: { color: '#2a2a45' } },
        axisLabel: { show: false },
        splitLine: { show: false },
        axisTick: { show: false },
      },
    ],
    yAxis: [
      {
        scale: true,
        splitArea: { show: false },
        axisLine: { lineStyle: { color: '#2a2a45' } },
        axisLabel: { color: '#6b6b80', fontSize: 11 },
        splitLine: { lineStyle: { color: '#2a2a45', type: 'dashed' } },
      },
      {
        scale: true,
        gridIndex: 1,
        splitNumber: 2,
        axisLine: { lineStyle: { color: '#2a2a45' } },
        axisLabel: { color: '#6b6b80', fontSize: 11, formatter: (v: number) => `${(v / 10000).toFixed(0)}万` },
        splitLine: { show: false },
      },
    ],
    dataZoom: [
      {
        type: 'inside',
        xAxisIndex: [0, 1],
        start: 60,
        end: 100,
      },
      {
        type: 'slider',
        xAxisIndex: [0, 1],
        bottom: 4,
        height: 20,
        start: 60,
        end: 100,
        borderColor: '#2a2a45',
        backgroundColor: 'rgba(22, 33, 62, 0.6)',
        fillerColor: 'rgba(212, 175, 55, 0.12)',
        handleStyle: { color: '#D4AF37', borderColor: '#D4AF37' },
        textStyle: { color: '#6b6b80' },
        dataBackground: {
          lineStyle: { color: '#2a2a45' },
          areaStyle: { color: 'rgba(212, 175, 55, 0.05)' },
        },
      },
    ],
    series: [
      {
        name: 'K线',
        type: 'candlestick',
        data: ohlc,
        itemStyle: {
          color: '#00ff88',
          color0: '#c0392b',
          borderColor: '#00ff88',
          borderColor0: '#c0392b',
        },
        markLine: markLineData.length > 0 ? {
          symbol: 'none',
          data: markLineData,
        } : undefined,
      },
      {
        name: '成交量',
        type: 'bar',
        xAxisIndex: 1,
        yAxisIndex: 1,
        data: volumes.map((v, i) => ({
          value: v,
          itemStyle: {
            color: changes[i] >= 0
              ? 'rgba(0, 255, 136, 0.5)'
              : 'rgba(192, 57, 43, 0.5)',
          },
        })),
      },
    ],
  }
})


function handleChartClick(params: any) {
  if (params.componentType === 'series' && params.seriesType === 'candlestick') {
    const date = props.data[params.dataIndex]?.date
    if (date) {
      emit('select-date', date)
    }
  }
}
</script>

<template>
  <div class="stock-chart-wrapper">
    <VChart
      ref="chartRef"
      class="stock-chart"
      :option="option"
      :theme="'dark'"
      autoresize
      @click="handleChartClick"
    />
  </div>
</template>

<style scoped>
.stock-chart-wrapper {
  width: 100%;
  height: 100%;
  min-height: 450px;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  overflow: hidden;
}

.stock-chart {
  width: 100%;
  height: 500px;
}

@media (max-width: 768px) {
  .stock-chart {
    height: 380px;
  }
  .stock-chart-wrapper {
    min-height: 350px;
  }
}
</style>

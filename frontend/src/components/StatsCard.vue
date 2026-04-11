<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{
  title: string
  value: string | number
  subtitle?: string
  trend?: 'up' | 'down' | 'neutral'
  icon?: string
}>(), {
  trend: 'neutral',
  icon: '&#9670;',
})

const trendClass = computed(() => `trend-${props.trend}`)

const displayValue = computed(() => {
  if (typeof props.value === 'number') {
    return props.value.toLocaleString('zh-CN', {
      maximumFractionDigits: 2,
      signDisplay: 'auto',
    })
  }
  return props.value
})
</script>

<template>
  <div :class="['stats-card', trendClass]">
    <div class="card-icon" v-html="icon" />
    <div class="card-body">
      <div class="card-title">{{ title }}</div>
      <div class="card-value">{{ displayValue }}</div>
      <div v-if="subtitle" class="card-subtitle">{{ subtitle }}</div>
    </div>
    <div v-if="trend === 'up'" class="card-trend up">&#9650;</div>
    <div v-else-if="trend === 'down'" class="card-trend down">&#9660;</div>
  </div>
</template>

<style scoped>
.stats-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 20px;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  transition: var(--transition-normal);
  position: relative;
  overflow: hidden;
}

.stats-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  width: 3px;
  height: 100%;
  background: var(--text-muted);
  transition: var(--transition-normal);
}

.stats-card:hover {
  border-color: rgba(212, 175, 55, 0.3);
  box-shadow: var(--shadow-glow);
  transform: translateY(-2px);
}

.stats-card:hover::before {
  background: var(--gold);
}

.card-icon {
  font-size: 22px;
  color: var(--gold);
  opacity: 0.7;
  flex-shrink: 0;
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--gold-light);
  border-radius: var(--radius-sm);
}

.card-body {
  flex: 1;
  min-width: 0;
}

.card-title {
  font-size: 12px;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 1px;
  margin-bottom: 4px;
}

.card-value {
  font-size: 24px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.2;
}

.card-subtitle {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;
}

.card-trend {
  font-size: 14px;
  flex-shrink: 0;
  padding: 4px 8px;
  border-radius: 4px;
}

.card-trend.up {
  color: var(--green);
  background: var(--green-light);
}

.card-trend.down {
  color: var(--red);
  background: var(--red-light);
}

/* 趋势样式 */
.trend-up .card-value {
  color: var(--green);
}

.trend-up::before {
  background: var(--green);
}

.trend-down .card-value {
  color: var(--red);
}

.trend-down::before {
  background: var(--red);
}

.trend-neutral .card-value {
  color: var(--text-primary);
}

@media (max-width: 768px) {
  .stats-card {
    padding: 14px;
  }

  .card-value {
    font-size: 20px;
  }

  .card-icon {
    width: 34px;
    height: 34px;
    font-size: 18px;
  }
}
</style>

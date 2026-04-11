<script setup lang="ts">
import { useRoute } from 'vue-router'
import { computed } from 'vue'

const route = useRoute()

const navItems = [
  { path: '/', label: '每日排盘', icon: '&#9775;' },
  { path: '/stock', label: '股票分析', icon: '&#9783;' },
  { path: '/backtest', label: '回测分析', icon: '&#9830;' },
]

const currentPath = computed(() => route.path)
</script>

<template>
  <div class="app-layout">
    <!-- 顶部导航 -->
    <nav class="app-nav">
      <div class="nav-brand">
        <span class="brand-icon">&#9775;</span>
        <span class="brand-text">MysticalDoor</span>
      </div>
      <div class="nav-links">
        <router-link
          v-for="item in navItems"
          :key="item.path"
          :to="item.path"
          :class="['nav-link', { active: currentPath === item.path || (item.path !== '/' && currentPath.startsWith(item.path)) }]"
        >
          <span class="nav-icon" v-html="item.icon" />
          <span class="nav-label">{{ item.label }}</span>
        </router-link>
      </div>
    </nav>

    <!-- 主内容 -->
    <main class="app-main">
      <router-view />
    </main>
  </div>
</template>

<style scoped>
.app-layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.app-nav {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 32px;
  height: 60px;
  background: var(--bg-card);
  border-bottom: 1px solid var(--border-color);
  position: sticky;
  top: 0;
  z-index: 100;
}

.nav-brand {
  display: flex;
  align-items: center;
  gap: 10px;
}

.brand-icon {
  font-size: 24px;
  color: var(--gold);
}

.brand-text {
  font-size: 18px;
  font-weight: 600;
  color: var(--gold);
  letter-spacing: 1px;
}

.nav-links {
  display: flex;
  gap: 4px;
}

.nav-link {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 18px;
  border-radius: var(--radius-sm);
  color: var(--text-secondary);
  text-decoration: none;
  font-size: 14px;
  transition: var(--transition-normal);
}

.nav-link:hover {
  color: var(--text-primary);
  background: rgba(212, 175, 55, 0.08);
}

.nav-link.active {
  color: var(--gold);
  background: var(--gold-light);
}

.nav-icon {
  font-size: 16px;
}

.app-main {
  flex: 1;
  padding: 24px 32px;
  max-width: 1400px;
  width: 100%;
  margin: 0 auto;
}

@media (max-width: 768px) {
  .app-nav {
    padding: 0 16px;
    flex-direction: column;
    height: auto;
    padding: 12px 16px;
    gap: 10px;
  }

  .nav-links {
    width: 100%;
    justify-content: center;
  }

  .nav-link {
    padding: 6px 12px;
    font-size: 13px;
  }

  .app-main {
    padding: 16px;
  }
}
</style>

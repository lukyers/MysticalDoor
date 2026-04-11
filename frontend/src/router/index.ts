import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'home',
    component: () => import('../views/HomeView.vue'),
    meta: { title: '每日排盘' },
  },
  {
    path: '/backtest',
    name: 'backtest',
    component: () => import('../views/BacktestView.vue'),
    meta: { title: '回测分析' },
  },
  {
    path: '/stock/:code?',
    name: 'stock',
    component: () => import('../views/StockView.vue'),
    meta: { title: '股票分析' },
  },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
})

// 路由守卫：更新页面标题
router.beforeEach((to, _from, next) => {
  const title = (to.meta.title as string) || 'MysticalDoor'
  document.title = `${title} - MysticalDoor`
  next()
})

export default router

import { defineAsyncComponent } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import LoadingState from '../components/LoadingState.vue'
import RouteLoadError from '../components/RouteLoadError.vue'

const pagePreloaders = []

function page(loader) {
  pagePreloaders.push(loader)
  return defineAsyncComponent({
    loader,
    delay: 260,
    timeout: 12000,
    loadingComponent: LoadingState,
    errorComponent: RouteLoadError,
    onError(error, retry, fail, attempts) {
      console.error('[Router] async page load failed', error)
      if (attempts <= 1) retry()
      else fail()
    }
  })
}

const routes = [
  { path: '/', name: 'home', component: page(() => import('../pages/Home.vue')) },
  { path: '/profile', name: 'profile', component: page(() => import('../pages/Profile.vue')) },
  { path: '/resources', name: 'resources', component: page(() => import('../pages/Resources.vue')) },
  { path: '/knowledge-graph', name: 'knowledge-graph', component: page(() => import('../pages/KnowledgeGraph.vue')) },
  { path: '/path', name: 'path', component: page(() => import('../pages/LearningPath.vue')) },
  { path: '/tutor', name: 'tutor', component: page(() => import('../pages/Tutor.vue')) },
  { path: '/exam', name: 'exam', component: page(() => import('../pages/Exam.vue')) },
  { path: '/report', name: 'report', component: page(() => import('../pages/Report.vue')) },
  { path: '/memory', name: 'memory', component: page(() => import('../pages/Memory.vue')) },
  { path: '/teacher', name: 'teacher', component: page(() => import('../pages/TeacherDashboard.vue')) },
  { path: '/knowledge', name: 'knowledge', component: page(() => import('../pages/Knowledge.vue')) },
  { path: '/iflytek', name: 'iflytek', component: page(() => import('../pages/IFlytek.vue')) },
  { path: '/system', name: 'system', component: page(() => import('../pages/About.vue')) },
  { path: '/about', redirect: '/system' },
  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() {
    return { top: 0 }
  }
})

if (typeof window !== 'undefined') {
  const preloadPages = () => {
    pagePreloaders.forEach(loader => loader().catch(() => {}))
  }
  if ('requestIdleCallback' in window) {
    window.requestIdleCallback(preloadPages, { timeout: 2500 })
  } else {
    window.setTimeout(preloadPages, 900)
  }
}

export default router

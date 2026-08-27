import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import './styles/global.css'

const app = createApp(App)

app.config.errorHandler = (err, instance, info) => {
  console.error('[GlobalError]', info, err)
  window.__EDUAGENT_LAST_ERROR__ = {
    type: 'vue',
    info,
    message: err?.message || String(err),
    time: new Date().toLocaleString()
  }
}

window.addEventListener('unhandledrejection', (event) => {
  console.error('[UnhandledRejection]', event.reason)
  window.__EDUAGENT_LAST_ERROR__ = {
    type: 'promise',
    info: 'unhandledrejection',
    message: event.reason?.message || String(event.reason),
    time: new Date().toLocaleString()
  }
})

app.use(router).mount('#app')

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      // 前端只认 /api，开发时由 Vite 转发到后端 8000，生产由 Nginx 转
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
  build: {
    // element-plus / echarts 单库 gzip 后约 340kB，属正常体积，放宽提示阈值
    chunkSizeWarningLimit: 1200,
    rollupOptions: {
      output: {
        // 把大依赖拆成独立 chunk，消除"单文件>500kB"提示，也利于浏览器缓存
        manualChunks: {
          vue: ['vue', 'vue-router'],
          element: ['element-plus', '@element-plus/icons-vue'],
          echarts: ['echarts'],
        },
      },
    },
  },
})

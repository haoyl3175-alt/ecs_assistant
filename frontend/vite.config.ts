import {defineConfig, loadEnv} from 'vite'
import vue from '@vitejs/plugin-vue'
import {resolve} from 'path'

export default defineConfig(({mode}) => {
    const env = loadEnv(mode, resolve(__dirname, '..'), '')
    const apiHost = env.VITE_API_HOST || 'localhost'
    const apiPort = env.VITE_API_PORT || '8001'
    const target = `http://${apiHost}:${apiPort}`

    return {
        plugins: [vue()],
        server: {
            port: 5173,
            proxy: {
                '/api': {
                    target,
                    changeOrigin: true,
                },
            },
        },
    }
})
import axios from 'axios'
import { ElMessage, ElLoading } from 'element-plus'

const request = axios.create({
  baseURL: '/api/v1',
  timeout: 120000
})

let loadingInstance = null
let loadingCount = 0

function startLoading() {
  loadingCount++
  if (loadingCount === 1) {
    loadingInstance = ElLoading.service({
      lock: true,
      text: '加载中...',
      background: 'rgba(0, 0, 0, 0.7)'
    })
  }
}

function endLoading() {
  loadingCount--
  if (loadingCount <= 0 && loadingInstance) {
    loadingInstance.close()
    loadingInstance = null
  }
}

request.interceptors.request.use(
  config => {
    if (config.showLoading !== false) {
      startLoading()
    }
    return config
  },
  error => {
    endLoading()
    return Promise.reject(error)
  }
)

request.interceptors.response.use(
  response => {
    endLoading()
    return response.data
  },
  error => {
    endLoading()
    ElMessage.error(error.message || '请求失败')
    return Promise.reject(error)
  }
)

export default request

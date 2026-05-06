import request from '@/utils/request'

export function getSystemMetrics() {
  return request({
    url: '/monitor/system',
    method: 'get'
  })
}

export function getAgentStatus() {
  return request({
    url: '/monitor/agents',
    method: 'get'
  })
}

export function getApiMetrics() {
  return request({
    url: '/monitor/api',
    method: 'get'
  })
}

export function getLLMMetrics() {
  return request({
    url: '/monitor/llm',
    method: 'get'
  })
}

export function getQueueStatus() {
  return request({
    url: '/monitor/queue',
    method: 'get'
  })
}

export function getDockerStatus() {
  return request({
    url: '/monitor/docker',
    method: 'get'
  })
}

export function getEvaluationMetrics() {
  return request({
    url: '/api/evaluate/metrics',
    method: 'get'
  })
}

export function getAgentEvaluation() {
  return request({
    url: '/api/evaluate/agents',
    method: 'get'
  })
}

export function getPerformanceEvaluation() {
  return request({
    url: '/api/evaluate/performance',
    method: 'get'
  })
}
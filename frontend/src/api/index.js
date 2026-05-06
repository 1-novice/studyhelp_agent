import request from '@/utils/request'

export const pluginApi = {
  getList() {
    return request({
      url: '/v1/plugins',
      method: 'get'
    })
  },
  getPlugin(subject) {
    return request({
      url: `/v1/plugins/${subject}`,
      method: 'get'
    })
  },
  load(subject) {
    return request({
      url: `/v1/plugins/${subject}/load`,
      method: 'post'
    })
  },
  unload(subject) {
    return request({
      url: `/v1/plugins/${subject}/unload`,
      method: 'post'
    })
  },
  update(subject) {
    return request({
      url: `/v1/plugins/${subject}/update`,
      method: 'post'
    })
  }
}

export const studentApi = {
  getProfile(studentId) {
    return request({
      url: `/v1/students/${studentId}/profile`,
      method: 'get'
    })
  },
  updateProfile(studentId, data) {
    return request({
      url: `/v1/students/${studentId}/profile`,
      method: 'put',
      data
    })
  }
}

export const jobApi = {
  getList(params) {
    return request({
      url: '/v1/jobs',
      method: 'get',
      params
    })
  },
  getDetail(jobId) {
    return request({
      url: `/v1/jobs/${jobId}`,
      method: 'get'
    })
  },
  getResult(jobId) {
    return request({
      url: `/v1/jobs/${jobId}/result`,
      method: 'get'
    })
  },
  submit(formData) {
    return request({
      url: '/v1/jobs',
      method: 'post',
      data: formData,
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  process(jobId) {
    return request({
      url: `/v1/jobs/${jobId}/process`,
      method: 'post'
    })
  },
  export(jobIds) {
    return request({
      url: '/v1/jobs/export',
      method: 'post',
      data: { job_ids: jobIds }
    })
  },
  delete(jobId) {
    return request({
      url: `/v1/jobs/${jobId}`,
      method: 'delete'
    })
  },
  batchDelete(jobIds) {
    return request({
      url: '/v1/jobs/batch',
      method: 'delete',
      data: { job_ids: jobIds }
    })
  }
}

export const systemApi = {
  getStatus() {
    return request({
      url: '/v1/system/status',
      method: 'get'
    })
  }
}
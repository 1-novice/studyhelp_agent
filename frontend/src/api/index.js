import request from '@/utils/request'

export const pluginApi = {
  getList() {
    return request({
      url: '/plugins',
      method: 'get'
    })
  },
  getPlugin(subject) {
    return request({
      url: `/plugins/${subject}`,
      method: 'get'
    })
  },
  load(subject) {
    return request({
      url: `/plugins/${subject}/load`,
      method: 'post'
    })
  },
  unload(subject) {
    return request({
      url: `/plugins/${subject}/unload`,
      method: 'post'
    })
  },
  update(subject) {
    return request({
      url: `/plugins/${subject}/update`,
      method: 'post'
    })
  }
}

export const studentApi = {
  getProfile(studentId) {
    return request({
      url: `/students/${studentId}/profile`,
      method: 'get'
    })
  },
  updateProfile(studentId, data) {
    return request({
      url: `/students/${studentId}/profile`,
      method: 'put',
      data
    })
  }
}

export const jobApi = {
  getList(params) {
    return request({
      url: '/jobs',
      method: 'get',
      params
    })
  },
  getDetail(jobId) {
    return request({
      url: `/jobs/${jobId}`,
      method: 'get'
    })
  },
  getResult(jobId) {
    return request({
      url: `/jobs/${jobId}/result`,
      method: 'get'
    })
  },
  submit(formData) {
    return request({
      url: '/jobs',
      method: 'post',
      data: formData,
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  process(jobId) {
    return request({
      url: `/jobs/${jobId}/process`,
      method: 'post'
    })
  },
  export(jobIds) {
    return request({
      url: '/jobs/export',
      method: 'post',
      data: { job_ids: jobIds }
    })
  }
}

export const systemApi = {
  getStatus() {
    return request({
      url: '/system/status',
      method: 'get'
    })
  }
}

import * as XLSX from 'xlsx'

export function exportToExcel(data, filename) {
  const worksheet = XLSX.utils.json_to_sheet(data)
  const workbook = XLSX.utils.book_new()
  XLSX.utils.book_append_sheet(workbook, worksheet, 'Sheet1')
  XLSX.writeFile(workbook, `${filename}.xlsx`)
}

export function formatDate(dateString) {
  if (!dateString) return '-'
  const date = new Date(dateString)
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

export function formatDateTime(dateString) {
  if (!dateString) return '-'
  const date = new Date(dateString)
  const datePart = formatDate(dateString)
  const hours = String(date.getHours()).padStart(2, '0')
  const minutes = String(date.getMinutes()).padStart(2, '0')
  const seconds = String(date.getSeconds()).padStart(2, '0')
  return `${datePart} ${hours}:${minutes}:${seconds}`
}

export function getStatusText(status) {
  const statusMap = {
    pending: '待处理',
    parsing: '解析中',
    evaluating: '评价中',
    generating: '反馈中',
    completed: '已完成',
    error: '出错'
  }
  return statusMap[status] || status
}

export function getStatusType(status) {
  const typeMap = {
    pending: 'warning',
    parsing: 'primary',
    evaluating: '',
    generating: 'info',
    completed: 'success',
    error: 'danger'
  }
  return typeMap[status] || 'info'
}

export function getSubjectIcon(subject) {
  const iconMap = {
    '数学': '📐',
    '语文': '📚',
    '英语': '🌍',
    '物理': '🔬',
    '化学': '🧪'
  }
  return iconMap[subject] || '📖'
}

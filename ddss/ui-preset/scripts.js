const state = {
  theme: 'light',
  vm: null,
  analyzing: false,
  requestId: null
}
function setTheme(next) {
  state.theme = next
  document.body.setAttribute('data-theme', next)
}
function initTheme() {
  const btn = document.getElementById('toggle-theme')
  btn.addEventListener('click', () => {
    setTheme(state.theme === 'light' ? 'dark' : 'light')
    renderAll()
  })
}
async function postAnalyze(payload) {
  const url = '/analyze'
  const isForm = payload instanceof FormData
  const headers = isForm ? {} : { 'Content-Type': 'application/json' }
  const body = isForm ? payload : JSON.stringify(payload)
  const res = await fetch(url, { method: 'POST', headers, body })
  return res.json()
}
async function getProgress(id) {
  const res = await fetch(`/progress/${id}`)
  return res.json()
}
function adaptVM(data) {
  const stats = {
    token_total: data.token_total ?? data.stats?.token_total ?? 0,
    sentence_count: data.sentence_count ?? data.stats?.sentence_count ?? 0,
    processing_ms: data.processing_ms ?? data.stats?.processing_ms ?? 0
  }
  const sentiment = {
    positive_rate: data.positive_rate ?? data.sentiment?.positive_rate ?? 0,
    negative_rate: data.negative_rate ?? data.sentiment?.negative_rate ?? 0,
    neutral_rate: data.neutral_rate ?? data.sentiment?.neutral_rate ?? 0,
    trend: data.trend ?? data.sentiment?.trend ?? []
  }
  const keywords = data.top_keywords ?? data.keywords ?? []
  const pos_counts = data.pos_counts ?? {}
  const wordcloud = data.wordcloud ?? []
  return { stats, sentiment, keywords, pos_counts, wordcloud }
}
function el(id) { return document.getElementById(id) }
function fmtPct(v) { return `${(v * 100).toFixed(2)}%` }
function fmtMs(v) { return `${v}` }
function setKPI() {
  const v = state.vm
  el('kpi-tokens').textContent = v.stats.token_total
  el('kpi-sentences').textContent = v.stats.sentence_count
  el('kpi-positive').textContent = fmtPct(v.sentiment.positive_rate || 0)
  el('kpi-duration').textContent = fmtMs(v.stats.processing_ms)
}
let chartTrend, chartPos, chartCloud
function createCharts() {
  chartTrend = echarts.init(el('chart-trend'), state.theme === 'dark' ? 'dark' : null)
  chartPos = echarts.init(el('chart-pos'), state.theme === 'dark' ? 'dark' : null)
  chartCloud = echarts.init(el('chart-cloud'), state.theme === 'dark' ? 'dark' : null)
}
function renderTrend() {
  const series = [
    { name: '正向', type: 'line', data: state.vm.sentiment.trend.map(x => x.pos || x.positive || 0) },
    { name: '负向', type: 'line', data: state.vm.sentiment.trend.map(x => x.neg || x.negative || 0) },
    { name: '中性', type: 'line', data: state.vm.sentiment.trend.map(x => x.neu || x.neutral || 0) }
  ]
  const opt = {
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: state.vm.sentiment.trend.map((_, i) => i + 1) },
    yAxis: { type: 'value' },
    series
  }
  chartTrend.setOption(opt)
}
function renderPos() {
  const d = state.vm.pos_counts
  const keys = Object.keys(d)
  const opt = {
    tooltip: { trigger: 'item' },
    series: [{ type: 'pie', radius: ['40%', '70%'], data: keys.map(k => ({ name: k, value: d[k] })) }]
  }
  chartPos.setOption(opt)
}
function renderCloud() {
  const data = state.vm.wordcloud.map(w => ({ name: w.text || w.word || '', value: w.weight || w.count || 1 }))
  const opt = {
    series: [{
      type: 'wordCloud',
      shape: 'circle',
      gridSize: 6,
      sizeRange: [12, 48],
      rotationRange: [-45, 45],
      textStyle: {
        color() {
          return `rgb(${Math.round(Math.random()*160)},${Math.round(Math.random()*160)},${Math.round(Math.random()*160)})`
        }
      },
      data
    }]
  }
  chartCloud.setOption(opt)
}
function renderTop() {
  const tbody = el('table-top')
  tbody.innerHTML = ''
  state.vm.keywords.slice(0, 50).forEach(k => {
    const tr = document.createElement('tr')
    const td1 = document.createElement('td')
    const td2 = document.createElement('td')
    td2.className = 'text-end'
    td1.textContent = k.word || k.text || ''
    td2.textContent = k.count || k.weight || 0
    tr.appendChild(td1)
    tr.appendChild(td2)
    tbody.appendChild(tr)
  })
}
function renderAll() {
  createCharts()
  setKPI()
  renderTrend()
  renderPos()
  renderCloud()
  renderTop()
}
function exportChart(instance, name) {
  const url = instance.getDataURL({ type: 'png', pixelRatio: 2, backgroundColor: state.theme === 'dark' ? '#111827' : '#ffffff' })
  const a = document.createElement('a')
  a.href = url
  a.download = `${name}.png`
  a.click()
}
function exportTopCsv() {
  const rows = [['word','count']].concat(state.vm.keywords.map(k => [k.word || k.text || '', k.count || k.weight || 0]))
  const csv = rows.map(r => r.map(x => `"${String(x).replace(/"/g,'""')}"`).join(',')).join('\n')
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = 'top_keywords.csv'
  a.click()
  URL.revokeObjectURL(url)
}
function setProgress(p) {
  const bar = el('progress-bar')
  bar.style.width = `${p}%`
  bar.textContent = `${p}%`
}
async function pollProgress(id) {
  let tries = 0
  setProgress(5)
  while (tries < 120) {
    const r = await getProgress(id)
    if (r && typeof r.progress === 'number') {
      setProgress(Math.min(95, r.progress))
    }
    if (r && r.done) break
    await new Promise(res => setTimeout(res, 1000))
    tries++
  }
}
async function startAnalyze() {
  if (state.analyzing) return
  state.analyzing = true
  el('status').textContent = '开始分析'
  setProgress(0)
  const file = el('file-input').files[0]
  const text = el('text-input').value.trim()
  let payload
  if (file) {
    payload = new FormData()
    payload.append('file', file)
  } else {
    payload = { text }
  }
  const r = await postAnalyze(payload)
  const id = r.request_id || r.id || null
  if (id) pollProgress(id)
  const vm = adaptVM(r)
  state.vm = vm
  setProgress(100)
  el('status').textContent = '分析完成'
  renderAll()
  state.analyzing = false
}
function bindActions() {
  el('btn-analyze').addEventListener('click', startAnalyze)
  el('export-trend').addEventListener('click', () => exportChart(chartTrend, 'trend'))
  el('export-pos').addEventListener('click', () => exportChart(chartPos, 'pos'))
  el('export-cloud').addEventListener('click', () => exportChart(chartCloud, 'cloud'))
  el('export-top').addEventListener('click', exportTopCsv)
}
function initMock() {
  const vm = {
    stats: { token_total: 15000, sentence_count: 620, processing_ms: 137000 },
    sentiment: { positive_rate: 0.42, negative_rate: 0.18, neutral_rate: 0.40, trend: Array.from({length:50},(_,i)=>({positive:Math.random(),negative:Math.random()/2,neutral:Math.random()/2})) },
    keywords: Array.from({length:50},(_,i)=>({word:`词${i+1}`,count:Math.round(Math.random()*200)})),
    pos_counts: { noun: 1200, verb: 600, adj: 400, adv: 300, pron: 200, prep: 180 },
    wordcloud: Array.from({length:80},(_,i)=>({text:`词${i+1}`,weight:Math.round(Math.random()*100)}))
  }
  state.vm = vm
}
function ready() {
  initTheme()
  bindActions()
  initMock()
  renderAll()
}
document.addEventListener('DOMContentLoaded', ready)


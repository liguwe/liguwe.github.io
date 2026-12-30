const $ = s => document.querySelector(s)
const $$ = s => [...document.querySelectorAll(s)]
const root = document.documentElement
$('#theme').onclick = () => {
  root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark'
  try { localStorage.theme = root.dataset.theme } catch {}
}
const viewer = $('#viewer')
viewer.onclick = () => viewer.close()
for (const img of $$('.body img')) {
  if (img.closest('a,button')) continue
  img.tabIndex = 0
  img.onclick = () => {
    const target = viewer.querySelector('img')
    target.src = img.currentSrc || img.src
    target.alt = img.alt
    viewer.showModal()
  }
  img.onkeydown = e => { if (e.key === 'Enter') img.click() }
}
let timeout
for (const btn of $$('.copy')) btn.onclick = async () => {
  try {
    await navigator.clipboard.writeText(btn.dataset.url)
    $('#notice').textContent = '链接已复制'
    clearTimeout(timeout)
    timeout = setTimeout(() => $('#notice').textContent = '', 1800)
  } catch { window.prompt('复制这条想法的链接', btn.dataset.url) }
}
if ($('.single')) {
  for (const tag of $$('.tag')) tag.onclick = () => {
    location.href = '../../index.html?tag=' + encodeURIComponent(tag.dataset.tag)
  }
}
if ($('aside')) {
  const cards = $$('article').map(el => ({
    el, tags:[...el.querySelectorAll('.tag')].map(t => t.dataset.tag)
  }))
  function filter() {
    const params = new URLSearchParams(location.search)
    const tag = params.get('tag'), year = params.get('year')
    for (const c of cards) {
      c.el.hidden = !!((year && year !== c.el.dataset.year) ||
        (tag && !c.tags.includes(tag)))
    }
    $('#none').hidden = cards.some(c => !c.el.hidden)
    for (const btn of $$('aside button,.tag')) {
      const active = btn.hasAttribute('data-reset') ? !(tag || year)
        : btn.dataset.tag === tag || btn.dataset.year === year
      btn.classList.toggle('current', active)
      btn.setAttribute('aria-pressed', String(active))
    }
  }
  for (const btn of $$('aside button,.tag,#none button')) btn.onclick = () => {
    const params = new URLSearchParams(location.search)
    if (btn.hasAttribute('data-reset')) {
      params.delete('tag')
      params.delete('year')
    } else {
      const key = btn.dataset.tag ? 'tag' : 'year'
      if (params.get(key) === btn.dataset[key]) params.delete(key)
      else params.set(key, btn.dataset[key])
    }
    history.pushState(null, '', location.pathname + (params.size ? '?' + params : ''))
    filter()
    $('main').scrollIntoView()
  }
  window.addEventListener('popstate', filter)
  filter()
  // Long-content 250px clamping (flomo rhythm) on home stream only — never clip photo-only cards
  for (const body of $$('article .body')) {
    if (body.scrollHeight <= 290) continue
    if (body.querySelector('img,video,iframe') && body.textContent.trim().length < 180) continue
    body.classList.add('is-clamped')
    const btn = document.createElement('button')
    btn.type = 'button'
    btn.className = 'clamp-toggle'
    btn.textContent = '展开'
    btn.onclick = () => {
      const clamped = body.classList.toggle('is-clamped')
      btn.textContent = clamped ? '展开' : '收起'
      if (clamped) body.closest('article')?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
    }
    body.after(btn)
  }
}

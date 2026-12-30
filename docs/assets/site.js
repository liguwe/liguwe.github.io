const $ = s => document.querySelector(s)
const $$ = s => [...document.querySelectorAll(s)]
const root = document.documentElement
$('#theme').onclick = () => {
  root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark'
  try { localStorage.theme = root.dataset.theme } catch {}
}
let timeout
for (const btn of $$('.copy')) btn.onclick = async () => {
  const url = location.protocol === 'file:' ? btn.dataset.url :
    new URL('./#' + btn.closest('article').id, location.href).href
  try {
    await navigator.clipboard.writeText(url)
    $('#notice').textContent = '链接已复制'
    clearTimeout(timeout)
    timeout = setTimeout(() => $('#notice').textContent = '', 1800)
  } catch { window.prompt('复制这条想法的链接', url) }
}
if ($('.home.populated')) {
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
  // Hidden cards are measured when they first appear. Keep manual expansion across filters.
  const observer = new ResizeObserver(entries => {
    for (const { target: body, contentRect } of entries) {
      if (contentRect.height <= 290) continue
      observer.unobserve(body)
      addToggle(body)
    }
  })
  for (const body of $$('article .body')) {
    if (body.querySelector('img,video,iframe') && body.textContent.trim().length < 180) continue
    observer.observe(body)
  }
  function addToggle(body) {
    const btn = document.createElement('button')
    btn.type = 'button'
    btn.className = 'clamp-toggle'
    const article = body.closest('article')
    function setExpanded(expanded) {
      body.classList.toggle('is-clamped', !expanded)
      btn.setAttribute('aria-expanded', String(expanded))
      btn.textContent = expanded ? '收起' : '展开'
    }
    setExpanded(location.hash === '#' + article.id)
    btn.onclick = () => {
      const expand = body.classList.contains('is-clamped')
      setExpanded(expand)
      if (!expand) article.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
    }
    body.after(btn)
  }
  window.addEventListener('hashchange', () => {
    $('article:target .clamp-toggle[aria-expanded="false"]')?.click()
  })
}

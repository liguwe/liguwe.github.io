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
if ($('#find')) {
  const input = $('#query input')
  const cards = $$('article').map(el => ({
    el, text:el.innerText.toLowerCase(), tags:[...el.querySelectorAll('.tag')].map(t => t.dataset.tag)
  }))
  function filter() {
    const params = new URLSearchParams(location.search)
    const tag = params.get('tag'), year = params.get('year')
    const q = input.value.trim().toLowerCase()
    for (const c of cards) {
      c.el.hidden = !!((year && year !== c.el.dataset.year) ||
        (tag && !c.tags.includes(tag)) || (q && !c.text.includes(q)))
    }
    $('#none').hidden = cards.some(c => !c.el.hidden)
    for (const btn of $$('aside button,.tag')) {
      const active = btn.hasAttribute('data-reset') ? !(tag || year || q)
        : btn.dataset.tag === tag || btn.dataset.year === year
      btn.classList.toggle('current', active)
      btn.setAttribute('aria-pressed', String(active))
    }
  }
  function search(open) {
    $('#query').hidden = !open
    if (open) {
      $('main').scrollIntoView()
      input.focus()
    } else {
      input.value = ''
      filter()
    }
  }
  for (const btn of $$('aside button,.tag,#none button')) btn.onclick = () => {
    const params = new URLSearchParams(location.search)
    if (btn.hasAttribute('data-reset')) {
      params.delete('tag')
      params.delete('year')
      search(false)
    } else {
      const key = btn.dataset.tag ? 'tag' : 'year'
      if (params.get(key) === btn.dataset[key]) params.delete(key)
      else params.set(key, btn.dataset[key])
    }
    history.pushState(null, '', location.pathname + (params.size ? '?' + params : ''))
    filter()
    $('main').scrollIntoView()
  }
  input.oninput = filter
  $('#find').onclick = () => search(true)
  $('#close').onclick = () => search(false)
  window.addEventListener('popstate', filter)
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && !viewer.open) search(false)
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault()
      search(true)
    }
  })
  filter()
}

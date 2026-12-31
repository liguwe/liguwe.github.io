function setupGallery(viewer) {
  const track = viewer.querySelector('.slides')
  const previous = viewer.querySelector('.prev')
  const next = viewer.querySelector('.next')
  const position = viewer.querySelector('.position')
  let origin, index, destination
  let lastWheel, distance, locked

  function select(i) {
    index = i
    const total = track.childElementCount
    previous.setAttribute('aria-disabled', String(i === 0))
    next.setAttribute('aria-disabled', String(i === total - 1))
    position.textContent = total > 1 ? (i + 1) + ' / ' + total : ''
    for (const slide of track.children) {
      slide.setAttribute('aria-hidden', String(slide !== track.children[i]))
    }
  }

  function moveBy(step) {
    const i = index + step
    if (!track.children[i]) return
    destination = i
    select(i)
    track.scrollTo({
      left: i * track.clientWidth,
      behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth'
    })
  }

  function openGroup(images, source) {
    origin = source
    destination = null
    lastWheel = distance = 0
    locked = false
    previous.hidden = next.hidden = position.hidden = images.length === 1
    const slides = images.map(img => {
      const slide = document.createElement('div')
      slide.className = 'slide'
      const full = new Image()
      full.alt = img.alt
      const sourceUrl = img.dataset.full || img.currentSrc || img.src
      full.src = sourceUrl
      full.draggable = false
      slide.append(full)
      return slide
    })
    track.replaceChildren(...slides)
    select(images.indexOf(source))
    viewer.showModal()
    track.scrollLeft = index * track.clientWidth
  }

  for (const card of document.querySelectorAll('.stream > article')) {
    const images = [...card.querySelectorAll('.body img')].filter(img => !img.closest('a,button'))
    for (const [i, img] of images.entries()) {
      img.tabIndex = 0
      img.setAttribute('role', 'button')
      img.setAttribute('aria-haspopup', 'dialog')
      if (!img.alt && !img.hasAttribute('aria-label')) img.setAttribute('aria-label', '放大图片 ' + (i + 1) + ' / ' + images.length)
      img.onclick = () => openGroup(images, img)
      img.onkeydown = e => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault()
          img.click()
        }
      }
    }
  }

  // 滑动时按可见图片更新序号。连续按方向键时保留目标，避免动画经过的图片改写它。
  function syncPosition() {
    if (!viewer.open || !track.clientWidth) return
    const offset = track.scrollLeft / track.clientWidth
    if (destination !== null && Math.abs(offset - destination) > .001) return
    destination = null
    const i = Math.round(offset)
    if (i !== index && track.children[i]) select(i)
  }
  track.onscroll = syncPosition
  track.onpointerdown = () => { destination = null }
  track.onscrollend = () => {
    destination = null
    syncPosition()
  }
  previous.onclick = () => moveBy(-1)
  next.onclick = () => moveBy(1)
  viewer.onclick = e => {
    if (!e.target.closest('button') || e.target.closest('.dismiss')) viewer.close()
  }
  viewer.onkeydown = e => {
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      e.preventDefault()
      moveBy(e.key === 'ArrowLeft' ? -1 : 1)
    }
  }
  // 触控板的一次滑动会产生多次滚轮事件，忽略同方向的惯性滚动。
  viewer.addEventListener('wheel', e => {
    if (e.ctrlKey || e.metaKey) return
    e.preventDefault()
    if (track.childElementCount < 2) return
    const delta = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY
    const now = performance.now()
    if (now - lastWheel > 150 || (delta * distance < 0 && Math.abs(delta) > 5)) {
      distance = 0
      locked = false
    }
    lastWheel = now
    if (locked) return
    distance += delta * (e.deltaMode === 0 ? 1 : e.deltaMode === 1 ? 16 : track.clientWidth)
    if (Math.abs(distance) >= 32) {
      locked = true
      moveBy(Math.sign(distance))
    }
  }, { passive: false })
  viewer.onclose = () => {
    if (viewer.open) return
    origin.focus({ preventScroll: true })
    track.replaceChildren()
    position.textContent = ''
  }
}

setupGallery(document.querySelector('#viewer'))

/**
 * 随鼠标移动的柔和光晕 + 点击时的涟漪小特效
 * 不阻挡点击（pointer-events: none），仅作视觉增强
 */

const RIPPLE_DURATION_MS = 800

export function initCursorEffects(): void {
  if (typeof document === 'undefined') return

  const root = document.body
  if (!root) return

  // 用于光晕位置的 CSS 变量（百分比，便于平滑）
  let mouseX = 50
  let mouseY = 50
  let rafId: number | null = null

  const glowEl = document.createElement('div')
  glowEl.setAttribute('aria-hidden', 'true')
  glowEl.className = 'cursor-glow'
  root.appendChild(glowEl)

  const updateGlowPosition = (): void => {
    root.style.setProperty('--mouse-x', `${mouseX}%`)
    root.style.setProperty('--mouse-y', `${mouseY}%`)
    rafId = null
  }

  const onMove = (e: MouseEvent): void => {
    mouseX = (e.clientX / window.innerWidth) * 100
    mouseY = (e.clientY / window.innerHeight) * 100
    if (rafId == null) {
      rafId = requestAnimationFrame(updateGlowPosition)
    }
  }

  const onClick = (e: MouseEvent): void => {
    const ripple = document.createElement('div')
    ripple.className = 'click-ripple'
    ripple.style.left = `${e.clientX}px`
    ripple.style.top = `${e.clientY}px`
    root.appendChild(ripple)
    // 下一帧触发动画（确保已挂载）
    requestAnimationFrame(() => {
      ripple.classList.add('click-ripple--active')
    })
    setTimeout(() => {
      ripple.remove()
    }, RIPPLE_DURATION_MS)
  }

  document.addEventListener('mousemove', onMove, { passive: true })
  document.addEventListener('click', onClick, { passive: true })
  // 初始化一次位置
  updateGlowPosition()
}

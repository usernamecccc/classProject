import './styles/base.css'
import { minesMapPoints } from './data/minesMap'
import { initCursorEffects } from './modules/cursorEffects'

/** 中国地图大致范围，用于将经纬度转为图上百分比位置 */
const CHINA_BOUNDS = { latMin: 18, latMax: 53, lngMin: 73, lngMax: 135 }

function coordToPercent(coord: [number, number]): { left: number; top: number } {
  const [lat, lng] = coord
  const left = ((lng - CHINA_BOUNDS.lngMin) / (CHINA_BOUNDS.lngMax - CHINA_BOUNDS.lngMin)) * 100
  const top = ((CHINA_BOUNDS.latMax - lat) / (CHINA_BOUNDS.latMax - CHINA_BOUNDS.latMin)) * 100
  return { left, top }
}

function showPopup(description: string, imageUrl?: string): void {
  const existing = document.getElementById('mines-popup-overlay')
  if (existing) existing.remove()

  const overlay = document.createElement('div')
  overlay.id = 'mines-popup-overlay'
  overlay.className = 'fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4'
  overlay.innerHTML = `
    <div class="mines-popup-content relative max-h-[85vh] w-full max-w-lg overflow-y-auto rounded-xl border border-stone-700 bg-stone-900 p-4 shadow-xl">
      <button type="button" class="absolute right-3 top-3 z-10 text-stone-400 hover:text-white" aria-label="关闭">×</button>
      <div class="popup-body pr-8 pt-2">
        ${imageUrl ? `<img src="${imageUrl}" alt="" class="mb-3 w-full rounded-lg border border-stone-700 object-cover max-h-48" loading="lazy" />` : ''}
        <div class="popup-text"></div>
      </div>
    </div>
  `

  const textEl = overlay.querySelector('.popup-text')!
  textEl.innerHTML = description

  const close = (): void => overlay.remove()
  overlay.querySelector('button')!.addEventListener('click', close)
  overlay.addEventListener('click', (e) => { if (e.target === overlay) close() })
  document.addEventListener('keydown', function esc(e: KeyboardEvent) {
    if (e.key === 'Escape') { close(); document.removeEventListener('keydown', esc) }
  })

  document.body.appendChild(overlay)
}

const root = document.getElementById('mines-root')
if (root) {
  root.className = 'flex flex-1 min-h-0 items-center justify-center bg-stone-950 p-4'
  root.innerHTML = `
    <div class="relative max-h-full w-full max-w-6xl">
      <img
        src="/images/china-map.jpg"
        alt="中国地图"
        class="block h-auto w-full object-contain"
      />
      ${minesMapPoints
        .map((point) => {
          const { left, top } = point.position ?? coordToPercent(point.coord)
          const hasImage = Boolean(point.imageUrl)
          return `
        <div class="mine-point-wrapper absolute z-10" style="left: ${left}%; top: ${top}%; width: ${hasImage ? '76px' : '0'}; height: ${hasImage ? '64px' : '0'};">
          <button
            type="button"
            class="mine-marker absolute h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-jade-400 bg-jade-500/90 shadow-lg transition hover:scale-125 hover:border-jade-300 left-0 top-0"
            title="${point.name}"
            data-point-id="${point.id}"
          >
            <span class="sr-only">${point.name}</span>
          </button>
          ${hasImage ? `<img src="${point.imageUrl}" alt="${point.name}" class="mine-point-thumb absolute left-3 top-1/2 h-16 w-16 -translate-y-1/2 rounded border border-stone-600 object-cover shadow" loading="lazy" />` : ''}
        </div>
      `
        })
        .join('')}
    </div>
  `

  root.querySelectorAll<HTMLButtonElement>('.mine-marker').forEach((btn) => {
    btn.addEventListener('click', () => {
      const id = btn.getAttribute('data-point-id')
      const point = minesMapPoints.find((p) => p.id === id)
      if (point) showPopup(point.description, point.imageUrl)
    })
  })
}

initCursorEffects()


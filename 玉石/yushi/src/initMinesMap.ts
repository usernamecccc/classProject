import 'leaflet/dist/leaflet.css'
import './styles/base.css'
import L from 'leaflet'
import { minesMapPoints } from './data/minesMap'

// 修复 Vite 打包后默认标记图标路径失效（使用 CDN 避免打包资源路径问题）
const LEAFLET_ICON_BASE = 'https://unpkg.com/leaflet@1.9.4/dist/images/'
L.Icon.Default.mergeOptions({
  iconUrl: `${LEAFLET_ICON_BASE}marker-icon.png`,
  iconRetinaUrl: `${LEAFLET_ICON_BASE}marker-icon-2x.png`,
  shadowUrl: `${LEAFLET_ICON_BASE}marker-shadow.png`,
})

/** 中国范围大致中心，缩放级别 4 可览全国 */
const MAP_CENTER: [number, number] = [35.5, 105]
const MAP_ZOOM = 4

export function initMinesMap(mapContainerId: string): void {
  const container = document.getElementById(mapContainerId)
  if (!container) return

  // 必须给容器明确高度，否则 Leaflet 会算出 0 高度，瓦片不显示
  const headerFooter = 52 + 48
  ;(container as HTMLElement).style.height = `calc(100vh - ${headerFooter}px)`
  ;(container as HTMLElement).style.minHeight = '400px'

  const mapEl = document.createElement('div')
  mapEl.id = 'mines-map'
  mapEl.style.width = '100%'
  mapEl.style.height = '100%'
  container.innerHTML = ''
  container.appendChild(mapEl)

  const map = L.map('mines-map', {
    center: MAP_CENTER,
    zoom: MAP_ZOOM,
    scrollWheelZoom: true,
  })

  // 在线瓦片底图（可缩放；若网络无法加载瓦片，仍可缩放与点击矿点）
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution:
      '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(map)

  // 以四个矿点为中心并留边距
  const bounds = L.latLngBounds(
    minesMapPoints.map((p) => p.coord as L.LatLngExpression)
  )
  map.fitBounds(bounds.pad(0.25))

  setTimeout(() => map.invalidateSize(), 0)

  minesMapPoints.forEach((point) => {
    const icon = point.iconUrl
      ? L.icon({
          iconUrl: point.iconUrl,
          iconSize: [32, 32],
          iconAnchor: [16, 32],
        })
      : undefined
    const marker = L.marker(point.coord, icon ? { icon } : {}).addTo(map)
    marker.bindPopup(point.description, {
      maxWidth: 380,
      className: 'mines-popup',
    })
  })
}

import './styles/base.css'
import { chapters } from './data/chapters'
import { renderChapters } from './renderChapters'
import { initScrollActivation } from './modules/scrollActivation'
import { initNavigation } from './modules/navigation'
import { initCursorEffects } from './modules/cursorEffects'

const root = document.getElementById('page-root')
if (!root) throw new Error('Missing #page-root')

renderChapters(chapters, root)
initScrollActivation()
initNavigation(chapters)
initCursorEffects()

// 打开页面时若带 hash，滚动到对应章节
const hash = window.location.hash
if (hash) {
  const section = document.querySelector(hash)
  if (section) {
    section.scrollIntoView({ behavior: 'instant', block: 'start' })
  }
}

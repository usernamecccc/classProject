import type { Chapter } from '../data/chapters'

export function initNavigation(chapters: Chapter[]): void {
  const nav = document.querySelector<HTMLElement>('#chapter-nav')
  if (!nav) return

  nav.innerHTML = chapters
    .map(
      (ch) => `
    <a
      href="#chapter-${ch.id}"
      class="nav-item rounded px-2 py-1.5 text-stone-500 transition hover:bg-stone-800/80 hover:text-jade-400"
      data-target="chapter-${ch.id}"
    >
      ${ch.title}
    </a>
  `
    )
    .join('')

  nav.addEventListener('click', (e) => {
    const link = (e.target as HTMLElement).closest<HTMLAnchorElement>('[data-target]')
    if (!link) return
    e.preventDefault()
    const id = link.dataset.target ?? ''
    const section = document.getElementById(id)
    if (section) {
      section.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  })

  function setActiveNav(activeId: string) {
    nav!.querySelectorAll('.nav-item').forEach((item) => {
      const isActive = (item as HTMLElement).dataset.target === activeId
      item.classList.toggle('text-jade-400', isActive)
      item.classList.toggle('text-stone-500', !isActive)
    })
  }

  document.addEventListener('chapter:enter', ((e: CustomEvent<{ id: string }>) => {
    setActiveNav(e.detail.id)
  }) as EventListener)

  // 初始根据 hash 高亮
  const hash = window.location.hash.slice(1)
  if (hash) setActiveNav(hash)
  else if (chapters[0]) setActiveNav(`chapter-${chapters[0].id}`)
}

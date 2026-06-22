const ACTIVE_CLASS = 'section--active'
const INACTIVE_CLASS = 'section--inactive'

export function initScrollActivation(): void {
  const sections = document.querySelectorAll<HTMLElement>('.section')
  if (!sections.length) return

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        const el = entry.target as HTMLElement
        if (entry.isIntersecting) {
          el.classList.remove(INACTIVE_CLASS)
          el.classList.add(ACTIVE_CLASS)
          const id = el.id
          if (id) {
            history.replaceState(null, '', `#${id}`)
            document.dispatchEvent(
              new CustomEvent<{ id: string }>('chapter:enter', { detail: { id } })
            )
          }
        } else {
          el.classList.remove(ACTIVE_CLASS)
          el.classList.add(INACTIVE_CLASS)
        }
      })
    },
    { threshold: 0.35, rootMargin: '0px' }
  )

  sections.forEach((section) => observer.observe(section))
}

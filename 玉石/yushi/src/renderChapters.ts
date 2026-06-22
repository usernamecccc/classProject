import type { Chapter } from './data/chapters'

export function renderChapters(chapters: Chapter[], root: HTMLElement): void {
  root.innerHTML = ''
  chapters.forEach((ch, index) => {
    const section = document.createElement('section')
    section.id = `chapter-${ch.id}`
    section.setAttribute('data-chapter-id', ch.id)
    section.className =
      'section section--inactive min-h-screen border-b border-stone-800/60 flex items-center py-16'

    const num = String(index + 1).padStart(2, '0')
    section.innerHTML = `
      <div class="mx-auto max-w-4xl px-4">
        <div class="grid gap-10 md:grid-cols-2 md:items-center">
          <div class="space-y-4">
            <p class="text-xs uppercase tracking-[0.25em] text-jade-400/90">
              第 ${num} 章
            </p>
            <h2 class="text-2xl font-semibold tracking-wide md:text-3xl">
              ${ch.title}
            </h2>
            <p class="text-sm text-stone-400">${ch.subtitle}</p>
            <p class="text-sm leading-relaxed text-stone-300">
              ${ch.summary}
            </p>
            <div class="pt-2">
              <a
                href="/${ch.id}.html"
                class="inline-flex items-center gap-1 rounded-full border border-jade-500/60 px-3 py-1.5 text-xs text-jade-300 transition hover:border-jade-400 hover:bg-jade-500/10"
              >
                了解更多
                <span aria-hidden="true">→</span>
              </a>
            </div>
          </div>
          <div class="relative aspect-[4/3] overflow-hidden rounded-2xl border border-stone-800/80 bg-stone-900/80">
            <img
              src="${ch.imageUrl}"
              alt="${ch.title}"
              loading="lazy"
              class="h-full w-full object-cover"
            />
          </div>
        </div>
      </div>
    `

    root.appendChild(section)
  })
}

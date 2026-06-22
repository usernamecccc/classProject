import './styles/base.css'
import { chapters } from './data/chapters'
import type { ChapterId } from './data/chapters'

/** 将 [superscript:N] 转为 <sup>N</sup>，用于参考文献角标 */
function withSuperscripts(text: string): string {
  return text.replace(
    /\[superscript:(\d+)\]/g,
    (_match, num: string) => `<sup class="align-baseline text-jade-400/80">${num}</sup>`
  )
}

export function renderChapterPage(chapterId: ChapterId, rootId: string): void {
  const root = document.getElementById(rootId)
  if (!root) {
    throw new Error(`Missing #${rootId}`)
  }

  const chapter = chapters.find((c) => c.id === chapterId)
  if (!chapter) {
    root.innerHTML =
      '<div class="mx-auto max-w-3xl px-4 py-16 text-sm text-stone-300">未找到章节内容。</div>'
    return
  }

  const detail = chapter.detail
  const chapterIndex = chapters.findIndex((c) => c.id === chapterId)
  const chapterNumber =
    chapterIndex >= 0 ? String(chapterIndex + 1).padStart(2, '0') : '--'

  const hasSteps = detail?.steps && detail.steps.length > 0
  const hasSections = !hasSteps && detail?.sections && detail.sections.length > 0

  const stepsCardsHtml = hasSteps
    ? `
    <section class="border-b border-stone-800/70">
      <div class="flex flex-row gap-6 overflow-x-auto px-4 py-10 md:py-14 md:max-w-7xl md:mx-auto">
        ${detail!.steps!
          .map(
            (step) => `
        <article class="flex-shrink-0 w-72 min-w-[280px] rounded-2xl border border-stone-800/80 bg-stone-900/60 overflow-hidden shadow-lg">
          <div class="aspect-[4/3] w-full bg-stone-800/80 overflow-hidden">
            ${step.imageUrl
              ? `<img src="${step.imageUrl}" alt="${step.title}" loading="lazy" class="h-full w-full object-cover" />`
              : `<div class="h-full w-full flex items-center justify-center text-stone-500 text-sm">图片待插入</div>`
            }
          </div>
          <div class="p-6 md:p-8 space-y-4">
            <h2 class="text-lg font-semibold tracking-wide text-jade-300/95 md:text-xl">${step.title}</h2>
            <div class="text-sm leading-relaxed text-stone-200">
              <p class="font-medium text-stone-300 mb-1">核心操作：</p>
              <p class="mb-4">${withSuperscripts(step.coreOperation)}</p>
              <p class="font-medium text-stone-300 mb-1">细节说明：</p>
              <p>${step.detail}</p>
            </div>
          </div>
        </article>
        `
          )
          .join('')}
      </div>
    </section>
  `
    : ''

  const bodySectionsHtml = hasSections
    ? detail!.sections!
        .map(
          (sec) => `
    <section class="border-b border-stone-800/70">
      <div class="mx-auto max-w-4xl px-4 py-10 md:py-14">
        ${
          sec.imageUrl || chapter.imageUrl
            ? `
        <div class="mb-8 overflow-hidden rounded-2xl border border-stone-800/80 bg-stone-900/80">
          <img
            src="${sec.imageUrl || chapter.imageUrl}"
            alt="${sec.title}"
            loading="lazy"
            class="h-auto w-full object-cover"
          />
        </div>
        `
            : ''
        }
        ${
          sec.images?.length
            ? `
        <div class="mb-8 grid grid-cols-2 gap-3 sm:grid-cols-3 md:gap-4">
          ${sec.images
            .map(
              (url, idx) => `
          <div class="overflow-hidden rounded-xl border border-stone-800/80 bg-stone-900/80">
            <img
              src="${url}"
              alt="${sec.title}（${idx + 1}）"
              loading="lazy"
              class="h-40 w-full object-cover sm:h-48 md:h-52"
            />
          </div>
          `
            )
            .join('')}
        </div>
        `
            : ''
        }
        <h2 class="mb-6 text-lg font-semibold tracking-wide text-jade-300/95 md:text-xl">
          ${sec.title}
        </h2>
        <div class="space-y-4 text-sm leading-relaxed text-stone-200">
          ${sec.paragraphs.map((p) => `<p>${p}</p>`).join('')}
        </div>
      </div>
    </section>
  `
        )
        .join('')
    : `
    <section class="border-b border-stone-800/70">
      <div class="mx-auto max-w-3xl px-4 py-10 space-y-6 text-sm leading-relaxed text-stone-200">
        ${
          detail?.paragraphs?.length
            ? detail.paragraphs
                .map(
                  (p) =>
                    `<p class="text-sm leading-relaxed text-stone-200">${p}</p>`
                )
                .join('')
            : ''
        }
      </div>
    </section>
  `

  root.innerHTML = `
    <section class="border-b border-stone-800/70 bg-gradient-to-b from-stone-950 to-stone-900/80">
      <div class="mx-auto flex max-w-4xl flex-col gap-8 px-4 pb-12 pt-10 md:flex-row md:items-center">
        <div class="space-y-4 md:w-1/2">
          <p class="text-xs uppercase tracking-[0.25em] text-jade-400/90">Chapter ${chapterNumber}</p>
          <h1 class="text-3xl font-semibold tracking-wide md:text-4xl">
            ${chapter.title}
          </h1>
          <p class="text-sm text-stone-400">${chapter.subtitle}</p>
          <p class="text-sm leading-relaxed text-stone-300">
            ${
              detail?.intro ??
              '在漫长的地质年代里，玉石从矿脉中孕育而生，最终走入人类的视野与叙事。'
            }
          </p>
        </div>
        <div class="md:w-1/2">
          <div
            class="relative aspect-[4/3] overflow-hidden rounded-3xl border border-stone-800/80 bg-stone-900/80 shadow-[0_20px_45px_rgba(0,0,0,0.45)]"
          >
            <img
              src="${chapter.imageUrl}"
              alt="${chapter.title}"
              loading="lazy"
              class="h-full w-full object-cover"
            />
          </div>
        </div>
      </div>
    </section>

    ${hasSteps ? stepsCardsHtml : bodySectionsHtml}

    <section>
      <div class="mx-auto max-w-3xl px-4 py-10 text-xs text-stone-500 space-y-2">
        <p>
          本页为“${chapter.title}”章节的延展阅读。你可以返回
          <a href="/#chapter-${chapter.id}" class="text-jade-300 hover:text-jade-200">总览页面</a>
          继续浏览其他章节。
        </p>
      </div>
    </section>
  `
}


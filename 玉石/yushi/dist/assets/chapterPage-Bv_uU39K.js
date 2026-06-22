import"./base-BOTp47pi.js";import{c}from"./chapters-CoqpZcFz.js";function h(i,r){var l;const a=document.getElementById(r);if(!a)throw new Error(`Missing #${r}`);const s=c.find(e=>e.id===i);if(!s){a.innerHTML='<div class="mx-auto max-w-3xl px-4 py-16 text-sm text-stone-300">未找到章节内容。</div>';return}const t=s.detail,d=c.findIndex(e=>e.id===i),x=d>=0?String(d+1).padStart(2,"0"):"--",m=(t==null?void 0:t.sections)&&t.sections.length>0?t.sections.map(e=>{var n;return`
    <section class="border-b border-stone-800/70">
      <div class="mx-auto max-w-4xl px-4 py-10 md:py-14">
        ${e.imageUrl||s.imageUrl?`
        <div class="mb-8 overflow-hidden rounded-2xl border border-stone-800/80 bg-stone-900/80">
          <img
            src="${e.imageUrl||s.imageUrl}"
            alt="${e.title}"
            loading="lazy"
            class="h-auto w-full object-cover"
          />
        </div>
        `:""}
        ${(n=e.images)!=null&&n.length?`
        <div class="mb-8 grid grid-cols-2 gap-3 sm:grid-cols-3 md:gap-4">
          ${e.images.map((o,p)=>`
          <div class="overflow-hidden rounded-xl border border-stone-800/80 bg-stone-900/80">
            <img
              src="${o}"
              alt="${e.title}（${p+1}）"
              loading="lazy"
              class="h-40 w-full object-cover sm:h-48 md:h-52"
            />
          </div>
          `).join("")}
        </div>
        `:""}
        <h2 class="mb-6 text-lg font-semibold tracking-wide text-jade-300/95 md:text-xl">
          ${e.title}
        </h2>
        <div class="space-y-4 text-sm leading-relaxed text-stone-200">
          ${e.paragraphs.map(o=>`<p>${o}</p>`).join("")}
        </div>
      </div>
    </section>
  `}).join(""):`
    <section class="border-b border-stone-800/70">
      <div class="mx-auto max-w-3xl px-4 py-10 space-y-6 text-sm leading-relaxed text-stone-200">
        ${(l=t==null?void 0:t.paragraphs)!=null&&l.length?t.paragraphs.map(e=>`<p class="text-sm leading-relaxed text-stone-200">${e}</p>`).join(""):""}
      </div>
    </section>
  `;a.innerHTML=`
    <section class="border-b border-stone-800/70 bg-gradient-to-b from-stone-950 to-stone-900/80">
      <div class="mx-auto flex max-w-4xl flex-col gap-8 px-4 pb-12 pt-10 md:flex-row md:items-center">
        <div class="space-y-4 md:w-1/2">
          <p class="text-xs uppercase tracking-[0.25em] text-jade-400/90">Chapter ${x}</p>
          <h1 class="text-3xl font-semibold tracking-wide md:text-4xl">
            ${s.title}
          </h1>
          <p class="text-sm text-stone-400">${s.subtitle}</p>
          <p class="text-sm leading-relaxed text-stone-300">
            ${(t==null?void 0:t.intro)??"在漫长的地质年代里，玉石从矿脉中孕育而生，最终走入人类的视野与叙事。"}
          </p>
        </div>
        <div class="md:w-1/2">
          <div
            class="relative aspect-[4/3] overflow-hidden rounded-3xl border border-stone-800/80 bg-stone-900/80 shadow-[0_20px_45px_rgba(0,0,0,0.45)]"
          >
            <img
              src="${s.imageUrl}"
              alt="${s.title}"
              loading="lazy"
              class="h-full w-full object-cover"
            />
          </div>
        </div>
      </div>
    </section>

    ${m}

    <section>
      <div class="mx-auto max-w-3xl px-4 py-10 text-xs text-stone-500 space-y-2">
        <p>
          本页为“${s.title}”章节的延展阅读。你可以返回
          <a href="/#chapter-${s.id}" class="text-jade-300 hover:text-jade-200">总览页面</a>
          继续浏览其他章节。
        </p>
      </div>
    </section>
  `}export{h as r};

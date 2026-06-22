import"./base-BOTp47pi.js";import{c as p}from"./chapters-CoqpZcFz.js";function m(i,n){n.innerHTML="",i.forEach((e,a)=>{const t=document.createElement("section");t.id=`chapter-${e.id}`,t.setAttribute("data-chapter-id",e.id),t.className="section section--inactive min-h-screen border-b border-stone-800/60 flex items-center py-16";const s=String(a+1).padStart(2,"0");t.innerHTML=`
      <div class="mx-auto max-w-4xl px-4">
        <div class="grid gap-10 md:grid-cols-2 md:items-center">
          <div class="space-y-4">
            <p class="text-xs uppercase tracking-[0.25em] text-jade-400/90">
              第 ${s} 章
            </p>
            <h2 class="text-2xl font-semibold tracking-wide md:text-3xl">
              ${e.title}
            </h2>
            <p class="text-sm text-stone-400">${e.subtitle}</p>
            <p class="text-sm leading-relaxed text-stone-300">
              ${e.summary}
            </p>
            <div class="pt-2">
              <a
                href="/${e.id}.html"
                class="inline-flex items-center gap-1 rounded-full border border-jade-500/60 px-3 py-1.5 text-xs text-jade-300 transition hover:border-jade-400 hover:bg-jade-500/10"
              >
                了解更多
                <span aria-hidden="true">→</span>
              </a>
            </div>
          </div>
          <div class="relative aspect-[4/3] overflow-hidden rounded-2xl border border-stone-800/80 bg-stone-900/80">
            <img
              src="${e.imageUrl}"
              alt="${e.title}"
              loading="lazy"
              class="h-full w-full object-cover"
            />
          </div>
        </div>
      </div>
    `,n.appendChild(t)})}const c="section--active",d="section--inactive";function u(){const i=document.querySelectorAll(".section");if(!i.length)return;const n=new IntersectionObserver(e=>{e.forEach(a=>{const t=a.target;if(a.isIntersecting){t.classList.remove(d),t.classList.add(c);const s=t.id;s&&(history.replaceState(null,"",`#${s}`),document.dispatchEvent(new CustomEvent("chapter:enter",{detail:{id:s}})))}else t.classList.remove(c),t.classList.add(d)})},{threshold:.35,rootMargin:"0px"});i.forEach(e=>n.observe(e))}function h(i){const n=document.querySelector("#chapter-nav");if(!n)return;n.innerHTML=i.map(t=>`
    <a
      href="#chapter-${t.id}"
      class="nav-item rounded px-2 py-1.5 text-stone-500 transition hover:bg-stone-800/80 hover:text-jade-400"
      data-target="chapter-${t.id}"
    >
      ${t.title}
    </a>
  `).join(""),n.addEventListener("click",t=>{const s=t.target.closest("[data-target]");if(!s)return;t.preventDefault();const o=s.dataset.target??"",r=document.getElementById(o);r&&r.scrollIntoView({behavior:"smooth",block:"start"})});function e(t){n.querySelectorAll(".nav-item").forEach(s=>{const o=s.dataset.target===t;s.classList.toggle("text-jade-400",o),s.classList.toggle("text-stone-500",!o)})}document.addEventListener("chapter:enter",(t=>{e(t.detail.id)}));const a=window.location.hash.slice(1);a?e(a):i[0]&&e(`chapter-${i[0].id}`)}const v=document.getElementById("page-root");if(!v)throw new Error("Missing #page-root");m(p,v);u();h(p);const l=window.location.hash;if(l){const i=document.querySelector(l);i&&i.scrollIntoView({behavior:"instant",block:"start"})}

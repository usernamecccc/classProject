import"./base-BOTp47pi.js";const d=[{id:"hetian",name:"和田玉",coord:[39.12,79.92],imageUrl:"/images/mines/hetian.jpg",description:`
      <div style="min-width:260px;max-width:360px;color:#e7e5e4;font-size:0.875rem;text-align:left;line-height:1.6;">
        <p style="font-weight:600;color:#6ee7b7;margin-bottom:0.5rem;">和田玉核心矿点</p>
        <p>
          新疆维吾尔自治区和田地区（昆仑山脉北麓，核心标注于和田市周边，延伸至且末、于田等地，参考坐标：东经79.92°，北纬37.12°）。核心矿点包括且末县塔特勒克苏地段、于田县阿拉玛斯地段等，是和田玉原生矿（山料）的主要分布区，玉龙喀什河、喀拉喀什河河床则是籽料的主要产出地<sup>3</sup><sup>8</sup>。
        </p>
      </div>
    `},{id:"dushan",name:"独山玉",coord:[32.7,113.5],imageUrl:"/images/mines/dushan.jpg",description:`
      <div style="min-width:260px;max-width:360px;color:#e7e5e4;font-size:0.875rem;text-align:left;line-height:1.6;">
        <p style="font-weight:600;color:#6ee7b7;margin-bottom:0.5rem;">独山玉矿点</p>
        <p>
          河南省南阳市卧龙区独山一带，为中国四大名玉之一。独山玉色泽丰富，以绿、白、紫、黄等为主，质地细腻，历史上多用于雕件与陈设品。矿体产于蚀变辉长岩体中，与区域变质作用密切相关。
        </p>
      </div>
    `},{id:"xiuyan",name:"岫岩玉",coord:[40.38,124.28],imageUrl:"/images/mines/xiuyan.jpg",description:`
      <div style="min-width:260px;max-width:360px;color:#e7e5e4;font-size:0.875rem;text-align:left;line-height:1.6;">
        <p style="font-weight:600;color:#6ee7b7;margin-bottom:0.5rem;">岫岩玉矿点</p>
        <p>
          辽宁省鞍山市岫岩满族自治县，以蛇纹石玉（岫玉）为主，亦有透闪石质软玉。储量丰富，开采历史久远，新石器时代红山文化玉料多来源于此。矿点分布于哈达碑、偏岭等地。
        </p>
      </div>
    `},{id:"lusongshi",name:"绿松石",coord:[32.03,111.53],imageUrl:"/images/mines/lusongshi.jpg",description:`
      <div style="min-width:260px;max-width:360px;color:#e7e5e4;font-size:0.875rem;text-align:left;line-height:1.6;">
        <p style="font-weight:600;color:#6ee7b7;margin-bottom:0.5rem;">绿松石矿点</p>
        <p>
          湖北省西北部，以竹山县、郧阳区等地为代表，为国内优质绿松石主产区。绿松石属磷酸盐矿物，色多天蓝、绿蓝，自古用于镶嵌与佩饰。湖北产区矿脉与围岩蚀变带发育，品质上乘。
        </p>
      </div>
    `}],n={latMin:18,latMax:53,lngMin:73,lngMax:135};function m(t){const[i,o]=t,e=(o-n.lngMin)/(n.lngMax-n.lngMin)*100,a=(n.latMax-i)/(n.latMax-n.latMin)*100;return{left:e,top:a}}function p(t,i){const o=document.getElementById("mines-popup-overlay");o&&o.remove();const e=document.createElement("div");e.id="mines-popup-overlay",e.className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4",e.innerHTML=`
    <div class="mines-popup-content relative max-h-[85vh] w-full max-w-lg overflow-y-auto rounded-xl border border-stone-700 bg-stone-900 p-4 shadow-xl">
      <button type="button" class="absolute right-3 top-3 z-10 text-stone-400 hover:text-white" aria-label="关闭">×</button>
      <div class="popup-body pr-8 pt-2">
        ${i?`<img src="${i}" alt="" class="mb-3 w-full rounded-lg border border-stone-700 object-cover max-h-48" loading="lazy" />`:""}
        <div class="popup-text"></div>
      </div>
    </div>
  `;const a=e.querySelector(".popup-text");a.innerHTML=t;const s=()=>e.remove();e.querySelector("button").addEventListener("click",s),e.addEventListener("click",r=>{r.target===e&&s()}),document.addEventListener("keydown",function r(c){c.key==="Escape"&&(s(),document.removeEventListener("keydown",r))}),document.body.appendChild(e)}const l=document.getElementById("mines-root");l&&(l.className="flex flex-1 min-h-0 items-center justify-center bg-stone-950 p-4",l.innerHTML=`
    <div class="relative max-h-full w-full max-w-6xl">
      <img
        src="/images/china-map.jpg"
        alt="中国地图"
        class="block h-auto w-full object-contain"
      />
      ${d.map(t=>{const{left:i,top:o}=t.position??m(t.coord),e=!!t.imageUrl;return`
        <div class="mine-point-wrapper absolute z-10" style="left: ${i}%; top: ${o}%; width: ${e?"60px":"0"}; height: ${e?"48px":"0"};">
          <button
            type="button"
            class="mine-marker absolute h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-jade-400 bg-jade-500/90 shadow-lg transition hover:scale-125 hover:border-jade-300 left-0 top-0"
            title="${t.name}"
            data-point-id="${t.id}"
          >
            <span class="sr-only">${t.name}</span>
          </button>
          ${e?`<img src="${t.imageUrl}" alt="${t.name}" class="mine-point-thumb absolute left-3 top-1/2 h-12 w-12 -translate-y-1/2 rounded border border-stone-600 object-cover shadow" loading="lazy" />`:""}
        </div>
      `}).join("")}
    </div>
  `,l.querySelectorAll(".mine-marker").forEach(t=>{t.addEventListener("click",()=>{const i=t.getAttribute("data-point-id"),o=d.find(e=>e.id===i);o&&p(o.description,o.imageUrl)})}));

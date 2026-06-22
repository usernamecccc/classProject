/**
 * 四大名玉矿点数据：用于第二章「山河之中」互动地图
 * 坐标格式 [纬度, 经度]（Leaflet 约定）
 */

export interface MinePoint {
  id: string
  name: string
  /** [lat, lng]，用于自动算位置；若设置了 position 则优先用 position */
  coord: [number, number]
  /**
   * 可选：手动指定标记在地图上的位置（百分比）。
   * left: 0–100，0 为图最左，100 为最右；
   * top: 0–100，0 为图最上，100 为最下。
   * 填此项后不再用 coord 计算位置，便于和你的中国地图图片对齐。
   */
  position?: { left: number; top: number }
  /** 弹窗内展示的 HTML 介绍 */
  description: string
  /** 可选：弹窗中显示的补充图片，放在 public/images/ 下，如 /images/mines/hetian.jpg */
  imageUrl?: string
  /** 可选：矿点标记图标，放在 public/images/ 下，如 /images/markers/hetian.png */
  iconUrl?: string
}

/** 可选：静态中国地图底图。设为 undefined 则仅用在线瓦片（可缩放、点击矿点看介绍） */
export const staticMapConfig: { url: string; bounds: [[number, number], [number, number]] } | undefined =
  undefined

export const minesMapPoints: MinePoint[] = [
  {
    id: 'hetian',
    name: '和田玉',
    coord: [39.12, 79.92],
    // position: { left: 11, top: 45 },
    imageUrl: '/images/mines/hetian.jpg',  // 补充图，放入 public/images/mines/ 后取消注释
    // iconUrl: '/images/markers/hetian.png',
    description: `
      <div style="min-width:260px;max-width:360px;color:#e7e5e4;font-size:0.875rem;text-align:left;line-height:1.6;">
        <p style="font-weight:600;color:#6ee7b7;margin-bottom:0.5rem;">和田玉核心矿点</p>
        <p>
          新疆维吾尔自治区和田地区（昆仑山脉北麓，核心标注于和田市周边，延伸至且末、于田等地，参考坐标：东经79.92°，北纬37.12°）。核心矿点包括且末县塔特勒克苏地段、于田县阿拉玛斯地段等，是和田玉原生矿（山料）的主要分布区，玉龙喀什河、喀拉喀什河河床则是籽料的主要产出地<sup>3</sup><sup>8</sup>。
        </p>
      </div>
    `,
  },
  {
    id: 'dushan',
    name: '独山玉',
    coord: [32.7, 113.5],
    imageUrl: '/images/mines/dushan.jpg',
    // iconUrl: '/images/markers/dushan.png',
    description: `
      <div style="min-width:260px;max-width:360px;color:#e7e5e4;font-size:0.875rem;text-align:left;line-height:1.6;">
        <p style="font-weight:600;color:#6ee7b7;margin-bottom:0.5rem;">独山玉矿点</p>
        <p>
          河南省南阳市卧龙区独山一带，为中国四大名玉之一。独山玉色泽丰富，以绿、白、紫、黄等为主，质地细腻，历史上多用于雕件与陈设品。矿体产于蚀变辉长岩体中，与区域变质作用密切相关。
        </p>
      </div>
    `,
  },
  {
    id: 'xiuyan',
    name: '岫岩玉',
    coord: [40.38, 124.28],
    imageUrl: '/images/mines/xiuyan.jpg',
    // iconUrl: '/images/markers/xiuyan.png',
    description: `
      <div style="min-width:260px;max-width:360px;color:#e7e5e4;font-size:0.875rem;text-align:left;line-height:1.6;">
        <p style="font-weight:600;color:#6ee7b7;margin-bottom:0.5rem;">岫岩玉矿点</p>
        <p>
          辽宁省鞍山市岫岩满族自治县，以蛇纹石玉（岫玉）为主，亦有透闪石质软玉。储量丰富，开采历史久远，新石器时代红山文化玉料多来源于此。矿点分布于哈达碑、偏岭等地。
        </p>
      </div>
    `,
  },
  {
    id: 'lusongshi',
    name: '绿松石',
    coord: [32.03, 111.53],
    imageUrl: '/images/mines/lusongshi.jpg',
    // iconUrl: '/images/markers/lusongshi.png',
    description: `
      <div style="min-width:260px;max-width:360px;color:#e7e5e4;font-size:0.875rem;text-align:left;line-height:1.6;">
        <p style="font-weight:600;color:#6ee7b7;margin-bottom:0.5rem;">绿松石矿点</p>
        <p>
          湖北省西北部，以竹山县、郧阳区等地为代表，为国内优质绿松石主产区。绿松石属磷酸盐矿物，色多天蓝、绿蓝，自古用于镶嵌与佩饰。湖北产区矿脉与围岩蚀变带发育，品质上乘。
        </p>
      </div>
    `,
  },
]

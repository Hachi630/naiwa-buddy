import { loadFont } from "@remotion/google-fonts/NotoSerifSC";
import { useVideoConfig } from "remotion";

// 大字用宋体（Noto Serif SC），小字用系统黑体
export const { fontFamily: SERIF } = loadFont("normal", { weights: ["600", "700"] });
export const SANS = '"Microsoft YaHei UI", "PingFang SC", "Noto Sans SC", sans-serif';

export const C = {
  cream: "#FFFBEA",
  creamDeep: "#FFF3C4",
  gold: "#F2C94C",
  ink: "#2B2418",
  inkSoft: "#7A6A45",
  red: "#C8202E",
};

// 奶蛙素材里身体的高度（像素），用来算缩放
export const PET_PX = 780;

/** 横版、竖版通用的排版尺寸。unit = 短边 / 1080。 */
export const useLayout = () => {
  const { width: W, height: H } = useVideoConfig();
  const vertical = H > W;
  const unit = Math.min(W, H) / 1080;
  return {
    W,
    H,
    vertical,
    unit,
    cx: W / 2,
    petH: vertical ? H * 0.42 : H * 0.56,          // 奶蛙全身显示多高
    footY: vertical ? H * 0.78 : H * 0.92,         // 脚踩在哪
    titleY: vertical ? H * 0.2 : H * 0.15,         // 大字放哪
    titleSize: (vertical ? 92 : 96) * unit,
    subSize: (vertical ? 48 : 44) * unit,
  };
};

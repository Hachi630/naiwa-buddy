import React from "react";
import { Img, interpolate, staticFile, useCurrentFrame } from "remotion";

const k = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** 两种弹法：
 *  hop：小跳（奶狗）
 *  egg：照奶蛋参考动图——蹲下蓄力 → 拉长起跳 → 空中停一下 → 落地压成饼 → 弹回原形 */
const motion = (mode: "hop" | "egg", t: number) => {
  if (mode === "egg") {
    const h = interpolate(t, [0, 8, 18, 24, 34, 46], [0, 0, 1, 1, 0, 0], k);
    const sy = interpolate(
      t,
      [0, 7, 12, 20, 30, 34, 37, 42, 46],
      [1, 0.82, 1.18, 1.02, 1.12, 0.62, 0.7, 1.06, 1],
      k,
    );
    const sx = interpolate(
      t,
      [0, 7, 12, 20, 30, 34, 37, 42, 46],
      [1, 1.14, 0.88, 0.99, 0.92, 1.34, 1.26, 0.96, 1],
      k,
    );
    return { h, sx, sy, jump: 0.5 };
  }
  const h = interpolate(t, [0, 6, 14, 22, 26, 40], [0, 0, 1, 0, 0, 0], k);
  const sy = interpolate(
    t,
    [0, 5, 10, 20, 23, 28, 40],
    [1, 0.9, 1.06, 1.02, 0.88, 1, 1],
    k,
  );
  return { h, sx: 2 - sy, sy, jump: 0.12 };
};

/** 一张透明背景的图，在地上弹跳（带影子） */
export const BouncyImg: React.FC<{
  src: string;
  x: number;
  y: number;
  height: number;
  aspect: number; // 宽 / 高
  mode: "hop" | "egg";
  offset?: number;
}> = ({ src, x, y, height, aspect, mode, offset = 0 }) => {
  const f = useCurrentFrame() + offset;
  const cycle = mode === "egg" ? 46 : 40;
  const t = ((f % cycle) + cycle) % cycle;
  const { h, sx, sy, jump } = motion(mode, t);
  const w = height * aspect;
  return (
    <>
      <div
        style={{
          position: "absolute",
          left: x - w * 0.38 * (1 - h * 0.3),
          top: y - height * 0.025,
          width: w * 0.76 * (1 - h * 0.3),
          height: height * 0.06,
          borderRadius: "50%",
          background: "rgba(120, 90, 30, 0.18)",
          filter: `blur(${height * 0.02}px)`,
          opacity: 1 - h * 0.5,
        }}
      />
      <Img
        src={staticFile(src)}
        style={{
          position: "absolute",
          left: x - w / 2,
          top: y - height - h * height * jump,
          width: w,
          height,
          scale: `${sx} ${sy}`,
          transformOrigin: "50% 100%",
        }}
      />
    </>
  );
};

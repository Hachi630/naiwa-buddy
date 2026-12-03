import React from "react";
import { interpolate, useCurrentFrame } from "remotion";

/** 奶蛋：用代码画的蛋形小家伙（绿眼睛、小扁嘴），会弹跳。
 *  弹跳节奏照着参考动图：蹲下蓄力 → 拉长起跳 → 空中停一下 → 落地压成饼 → 弹回原形。 */
const CYCLE = 46;

const bounce = (t: number) => {
  const k = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
  // 高度（0~1）、横向缩放、纵向缩放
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
  return { h, sx, sy };
};

export const Egg: React.FC<{
  x: number;
  y: number;
  size: number;
  offset?: number;
  jump?: number;
}> = ({ x, y, size, offset = 0, jump = 0.55 }) => {
  const f = useCurrentFrame();
  const t = (((f + offset) % CYCLE) + CYCLE) % CYCLE;
  const { h, sx, sy } = bounce(t);
  const w = size * 0.83;
  const lift = h * size * jump;
  return (
    <>
      {/* 地上的影子：跳得越高越小越淡 */}
      <div
        style={{
          position: "absolute",
          left: x - w * 0.45 * (1 - h * 0.35),
          top: y - size * 0.03,
          width: w * 0.9 * (1 - h * 0.35),
          height: size * 0.07,
          borderRadius: "50%",
          background: "rgba(120, 90, 30, 0.18)",
          filter: `blur(${size * 0.02}px)`,
          opacity: 1 - h * 0.5,
        }}
      />
      <svg
        viewBox="0 0 100 120"
        width={w}
        height={size}
        style={{
          position: "absolute",
          left: x - w / 2,
          top: y - size - lift,
          scale: `${sx} ${sy}`,
          transformOrigin: "50% 100%",
          overflow: "visible",
        }}
      >
        <defs>
          <radialGradient id="eggBody" cx="38%" cy="30%" r="80%">
            <stop offset="0%" stopColor="#FCE6A0" />
            <stop offset="55%" stopColor="#F2CD6A" />
            <stop offset="100%" stopColor="#D9A944" />
          </radialGradient>
        </defs>
        <path
          d="M50 3 C79 3 97 44 97 75 C97 102 77 119 50 119 C23 119 3 102 3 75 C3 44 21 3 50 3 Z"
          fill="url(#eggBody)"
        />
        {/* 眼睛 */}
        {[35, 65].map((ex) => (
          <g key={ex}>
            <circle cx={ex} cy={45} r={8.2} fill="#6BAA3E" />
            <circle cx={ex} cy={45} r={4.6} fill="#111" />
            <circle cx={ex - 1.6} cy={43.2} r={1.5} fill="#fff" />
          </g>
        ))}
        {/* 小扁嘴 */}
        <path d="M40 58 Q50 54 60 58 Q50 62 40 58 Z" fill="#E4B26F" />
        <path
          d="M41 58.4 Q50 61.4 59 58.4"
          stroke="#B9874A"
          strokeWidth={0.9}
          fill="none"
        />
      </svg>
    </>
  );
};

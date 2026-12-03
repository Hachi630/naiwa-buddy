import React from "react";
import { interpolate, useCurrentFrame } from "remotion";

/** 奶狗：用代码画的（照着设定图：黄色圆身子、奶白肚皮、长耳朵垂下来、绿眼睛、吐舌头、两只前爪举在胸前、尾巴翘起来）。
 *  动作：尾巴快速摇、耳朵晃、隔一会儿小跳一下，两边冒"开心线"。 */
const HOP = 40;

export const Dog: React.FC<{
  x: number;
  y: number;
  size: number;
  offset?: number;
}> = ({ x, y, size, offset = 0 }) => {
  const f = useCurrentFrame() + offset;
  const k = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
  const t = ((f % HOP) + HOP) % HOP;
  const hop = interpolate(t, [0, 6, 14, 22, 26, 40], [0, 0, 1, 0, 0, 0], k);
  const sy = interpolate(
    t,
    [0, 5, 10, 20, 23, 28, 40],
    [1, 0.9, 1.06, 1.02, 0.88, 1, 1],
    k,
  );
  const sx = 2 - sy;
  const tail = Math.sin(f * 0.9) * 22;
  const ear = Math.sin(f * 0.25) * 6 + hop * 8;
  const w = size * 0.86;
  const lines = 0.5 + 0.5 * Math.sin(f * 0.6);
  return (
    <>
      <div
        style={{
          position: "absolute",
          left: x - w * 0.4,
          top: y - size * 0.03,
          width: w * 0.8 * (1 - hop * 0.25),
          height: size * 0.06,
          marginLeft: w * 0.1 * hop * 0.25,
          borderRadius: "50%",
          background: "rgba(120, 90, 30, 0.18)",
          filter: `blur(${size * 0.02}px)`,
        }}
      />
      <svg
        viewBox="0 0 120 140"
        width={w}
        height={size}
        style={{
          position: "absolute",
          left: x - w / 2,
          top: y - size - hop * size * 0.12,
          scale: `${sx} ${sy}`,
          transformOrigin: "50% 100%",
          overflow: "visible",
        }}
      >
        <defs>
          <radialGradient id="dogBody" cx="40%" cy="30%" r="85%">
            <stop offset="0%" stopColor="#FFE07A" />
            <stop offset="60%" stopColor="#F6C93C" />
            <stop offset="100%" stopColor="#E0A92A" />
          </radialGradient>
          <radialGradient id="dogBelly" cx="45%" cy="35%" r="70%">
            <stop offset="0%" stopColor="#FBEBC4" />
            <stop offset="100%" stopColor="#EFD8A0" />
          </radialGradient>
        </defs>
        {/* 开心线 */}
        <g
          stroke="#F2B93A"
          strokeWidth={3.2}
          strokeLinecap="round"
          opacity={lines}
        >
          <line x1={4} y1={76} x2={13} y2={83} />
          <line x1={2} y1={88} x2={12} y2={88} />
          <line x1={5} y1={99} x2={13} y2={94} />
          <line x1={116} y1={76} x2={107} y2={83} />
          <line x1={118} y1={88} x2={108} y2={88} />
          <line x1={115} y1={99} x2={107} y2={94} />
        </g>
        {/* 尾巴（在身体后面，绕根部摇） */}
        <g transform={`rotate(${tail} 86 112)`}>
          <path
            d="M84 116 C96 112 100 100 96 90 C94 84 102 82 104 88 C110 102 102 120 88 124 Z"
            fill="url(#dogBody)"
          />
        </g>
        {/* 身体和肚皮 */}
        <ellipse cx={60} cy={98} rx={33} ry={37} fill="url(#dogBody)" />
        <ellipse cx={60} cy={106} rx={20} ry={23} fill="url(#dogBelly)" />
        {/* 脚 */}
        {[46, 74].map((fx) => (
          <g key={fx}>
            <rect
              x={fx - 10}
              y={122}
              width={20}
              height={14}
              rx={7}
              fill="url(#dogBody)"
            />
            <line
              x1={fx - 3}
              y1={130}
              x2={fx - 3}
              y2={136}
              stroke="#D69E25"
              strokeWidth={1}
            />
            <line
              x1={fx + 3}
              y1={130}
              x2={fx + 3}
              y2={136}
              stroke="#D69E25"
              strokeWidth={1}
            />
          </g>
        ))}
        {/* 头 */}
        <ellipse cx={60} cy={50} rx={33} ry={31} fill="url(#dogBody)" />
        {/* 长耳朵（左右各一只，绕耳根晃） */}
        <g transform={`rotate(${8 + ear} 34 34)`}>
          <ellipse cx={27} cy={62} rx={12} ry={27} fill="url(#dogBody)" />
        </g>
        <g transform={`rotate(${-8 - ear} 86 34)`}>
          <ellipse cx={93} cy={62} rx={12} ry={27} fill="url(#dogBody)" />
        </g>
        {/* 眼睛 */}
        {[47, 73].map((ex) => (
          <g key={ex}>
            <circle cx={ex} cy={48} r={7.2} fill="#7CB656" />
            <circle cx={ex} cy={48} r={4.4} fill="#111" />
            <circle cx={ex - 1.5} cy={46.3} r={1.4} fill="#fff" />
          </g>
        ))}
        {/* 嘴和舌头 */}
        <path
          d="M51 61 Q60 64 69 61"
          stroke="#3A2A12"
          strokeWidth={1.4}
          fill="none"
          strokeLinecap="round"
        />
        <path
          d="M55 62.5 L65 62.5 L65 68 Q65 73 60 73 Q55 73 55 68 Z"
          fill="#F07A93"
        />
        <line
          x1={60}
          y1={63.5}
          x2={60}
          y2={69}
          stroke="#D05774"
          strokeWidth={0.9}
        />
        {/* 举在胸前的两只前爪 */}
        {[50, 70].map((px) => (
          <g key={px}>
            <ellipse
              cx={px}
              cy={87}
              rx={9}
              ry={8}
              fill="url(#dogBody)"
              stroke="#E2AA2E"
              strokeWidth={0.8}
            />
            <line
              x1={px - 2.5}
              y1={89}
              x2={px - 2.5}
              y2={94}
              stroke="#D69E25"
              strokeWidth={0.8}
            />
            <line
              x1={px + 2.5}
              y1={89}
              x2={px + 2.5}
              y2={94}
              stroke="#D69E25"
              strokeWidth={0.8}
            />
          </g>
        ))}
      </svg>
    </>
  );
};

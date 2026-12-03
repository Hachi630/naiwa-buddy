import React from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";
import { C, SANS, SERIF } from "../theme";

const ease = Easing.bezier(0.16, 1, 0.3, 1);

/** 发布会风格的大字：淡入 + 往上飘一点 */
export const Title: React.FC<{
  text: string;
  x: number;
  y: number;
  size: number;
  delay?: number;
  out?: number; // 第几帧开始淡出
  color?: string;
  align?: "center" | "left";
  serif?: boolean;
  weight?: number;
  maxWidth?: number;
}> = ({
  text,
  x,
  y,
  size,
  delay = 0,
  out,
  color = C.ink,
  align = "center",
  serif = true,
  weight = 700,
  maxWidth,
}) => {
  const f = useCurrentFrame();
  return (
    <div
      style={{
        position: "absolute",
        left: align === "center" ? x - (maxWidth ?? 1600) / 2 : x,
        top: y - size * 0.6,
        width: maxWidth ?? 1600,
        textAlign: align,
        fontFamily: serif ? SERIF : SANS,
        fontWeight: weight,
        fontSize: size,
        lineHeight: 1.25,
        color,
        letterSpacing: serif ? "0.04em" : "0.02em",
        opacity:
          interpolate(f, [delay, delay + 18], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: ease,
          }) *
          (out === undefined
            ? 1
            : interpolate(f, [out, out + 12], [1, 0], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              })),
        translate: interpolate(
          f,
          [delay, delay + 24],
          ["0px 28px", "0px 0px"],
          {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: ease,
          },
        ),
      }}
    >
      {text}
    </div>
  );
};

/** Windows 风格的鼠标箭头。click: 0~1 按下的程度 */
export const Cursor: React.FC<{
  x: number;
  y: number;
  size?: number;
  click?: number;
  hand?: boolean;
}> = ({ x, y, size = 44, click = 0, hand = false }) => (
  <div
    style={{
      position: "absolute",
      left: x,
      top: y,
      width: size,
      height: size * 1.4,
      scale: String(1 - click * 0.15),
      transformOrigin: "0 0",
    }}
  >
    {hand ? (
      <div
        style={{
          fontSize: size * 1.1,
          lineHeight: 1,
          translate: `${-size * 0.35}px ${-size * 0.1}px`,
        }}
      >
        👆
      </div>
    ) : (
      <svg viewBox="0 0 20 28" width={size} height={size * 1.4}>
        <path
          d="M1 1 L1 22 L6.5 17 L10.5 26 L14 24.4 L10 15.6 L17 15.6 Z"
          fill="#fff"
          stroke="#111"
          strokeWidth="1.4"
          strokeLinejoin="round"
        />
      </svg>
    )}
  </div>
);

/** 奶蛙的对话气泡（和桌宠里的样子一样：奶白底、金边、下面一个小尖角） */
export const Bubble: React.FC<{
  text: string;
  x: number;
  y: number;
  size: number;
  delay?: number;
  out?: number;
}> = ({ text, x, y, size, delay = 0, out }) => {
  const f = useCurrentFrame();
  const pop = interpolate(f, [delay, delay + 10], [0.6, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.34, 1.56, 0.64, 1),
  });
  const op =
    interpolate(f, [delay, delay + 6], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }) *
    (out === undefined
      ? 1
      : interpolate(f, [out, out + 8], [1, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        }));
  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        translate: "-50% -100%",
        opacity: op,
        scale: String(pop),
        transformOrigin: "50% 100%",
      }}
    >
      <div
        style={{
          background: C.cream,
          border: `${Math.max(2, size * 0.08)}px solid #8A6A1E`,
          borderRadius: size * 0.7,
          padding: `${size * 0.45}px ${size * 0.8}px`,
          fontFamily: SANS,
          fontSize: size,
          color: C.ink,
          whiteSpace: "nowrap",
          boxShadow: "0 6px 18px rgba(80,60,10,0.12)",
        }}
      >
        {text}
      </div>
      <div
        style={{
          width: size * 0.7,
          height: size * 0.7,
          background: C.cream,
          borderRight: `${Math.max(2, size * 0.08)}px solid #8A6A1E`,
          borderBottom: `${Math.max(2, size * 0.08)}px solid #8A6A1E`,
          rotate: "45deg",
          margin: `-${size * 0.38}px auto 0`,
        }}
      />
    </div>
  );
};

/** 从某个点往上飘的爱心 */
export const Hearts: React.FC<{
  x: number;
  y: number;
  size: number;
  start?: number;
  count?: number;
  every?: number;
}> = ({ x, y, size, start = 0, count = 8, every = 9 }) => {
  const f = useCurrentFrame();
  return (
    <>
      {Array.from({ length: count }).map((_, i) => {
        const t = f - start - i * every;
        if (t < 0 || t > 50) return null;
        const dx = Math.sin(i * 2.3) * size * 1.6;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: x + dx + Math.sin(t / 8 + i) * size * 0.3,
              top: y - t * size * 0.06,
              fontSize: size * (0.8 + (i % 3) * 0.2),
              opacity: interpolate(t, [0, 6, 36, 50], [0, 1, 1, 0]),
              translate: "-50% -50%",
            }}
          >
            {["❤", "💛", "🧡"][i % 3]}
          </div>
        );
      })}
    </>
  );
};

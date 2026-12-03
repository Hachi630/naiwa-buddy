import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { Cursor, Title } from "../components/ui";
import { C, useLayout } from "../theme";

/** 0:00 全黑里一个光标在闪 → 淡入奶白色桌面，光标慢慢移动，"你的桌面，有点太安静了。" */
export const Opening: React.FC = () => {
  const f = useCurrentFrame();
  const L = useLayout();
  const blink = f < 110 ? (Math.floor(f / 15) % 2 === 0 ? 1 : 0.15) : 1;
  const cream = interpolate(f, [105, 135], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const move = interpolate(f, [130, 240], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.bezier(0.45, 0, 0.55, 1) });
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <AbsoluteFill style={{ background: C.cream, opacity: cream }} />
      <div style={{ opacity: blink }}>
        <Cursor x={L.cx + move * L.W * 0.18} y={L.H * 0.5 + move * L.H * 0.06} size={46 * L.unit} />
      </div>
      <Title text="你的桌面，有点太安静了。" x={L.cx} y={L.H * 0.36} size={L.titleSize * 0.8} delay={145} out={226} />
    </AbsoluteFill>
  );
};

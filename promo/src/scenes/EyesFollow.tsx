import { AbsoluteFill, useCurrentFrame } from "remotion";
import { PetClip } from "../components/PetClip";
import { Cursor, Title } from "../components/ui";
import { C, useLayout } from "../theme";

/** 0:20 光标绕着奶蛙画圈，眼珠一直跟着转。"它一直看着你。"
 *  素材 idle_gaze 从第 60 帧开始转眼珠：一圈 2.5 秒，方向 (cos, 0.7·sin)，这里的光标走同样的圈。 */
export const EyesFollow: React.FC = () => {
  const f = useCurrentFrame();
  const L = useLayout();
  const a = (f / 30) * ((2 * Math.PI) / 2.5);
  const headX = L.cx;
  const headY = L.footY - L.petH * 0.86;
  const R = L.petH * 0.8; // 横向半径；纵向更扁，光标不会跑到身体上
  return (
    <AbsoluteFill style={{ background: C.cream, overflow: "hidden" }}>
      <PetClip
        clip="idle_gaze"
        x={L.cx}
        y={L.footY}
        height={L.petH}
        startAt={60}
      />
      <Cursor
        x={headX + Math.cos(a) * R}
        y={headY - L.petH * 0.05 + Math.sin(a) * R * 0.32}
        size={46 * L.unit}
      />
      <Title
        text="它一直看着你"
        x={L.cx}
        y={L.titleY}
        size={L.titleSize}
        delay={2}
      />
    </AbsoluteFill>
  );
};

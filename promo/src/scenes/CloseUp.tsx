import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { PetClip } from "../components/PetClip";
import { Title } from "../components/ui";
import { C, useLayout } from "../theme";

/** 0:13 推近到脸，眨一下眼。"奶蛙。" → "住在你桌面上的小家伙。" */
export const CloseUp: React.FC = () => {
  const f = useCurrentFrame();
  const L = useLayout();
  const k = interpolate(f, [0, 42], [0, 1], {
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.65, 0, 0.35, 1),
  });
  const bigH = L.vertical ? L.H * 1.5 : L.H * 2.3;
  const ph = L.petH + (bigH - L.petH) * k;
  // 脸（眼睛附近）在身体从脚往上 0.86 的地方；推近后把脸放到画面的一侧，另一侧放字
  const faceX = L.vertical ? L.cx : L.W * 0.66;
  const faceY = L.vertical ? L.H * 0.36 : L.H * 0.5;
  const x = L.cx + (faceX - L.cx) * k;
  const footY = L.footY + (faceY + ph * 0.86 - L.footY) * k;
  // 第 52 帧眨眼（素材第 36 帧是眨眼），之后停在第 59 帧（还没开始转眼珠）
  const clipF = Math.min(59, Math.max(0, f - 16));
  const tx = L.vertical ? L.cx : L.W * 0.08;
  const ty = L.vertical ? L.H * 0.76 : L.H * 0.44;
  return (
    <AbsoluteFill style={{ background: C.cream, overflow: "hidden" }}>
      <PetClip clip="idle_gaze" x={x} y={footY} height={ph} frame={clipF} />
      <Title
        text="奶蛙"
        x={tx}
        y={ty}
        size={L.titleSize * 1.5}
        delay={40}
        align={L.vertical ? "center" : "left"}
        maxWidth={L.vertical ? L.W : L.W * 0.4}
      />
      <Title
        text="住在你桌面上的小家伙"
        x={tx}
        y={ty + L.titleSize * 1.35}
        size={L.subSize * 1.15}
        delay={78}
        serif={false}
        weight={400}
        color={C.inkSoft}
        align={L.vertical ? "center" : "left"}
        maxWidth={L.vertical ? L.W : L.W * 0.45}
      />
    </AbsoluteFill>
  );
};

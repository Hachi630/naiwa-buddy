import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { Dog } from "../components/Dog";
import { Egg } from "../components/Egg";
import { Title } from "../components/ui";
import { C, SANS, useLayout } from "../theme";

export const NEXTUP_FRAMES = 135;

/** 结尾前预告：下一个更新是奶狗和奶蛋（两个都是用代码画的） */
export const NextUp: React.FC = () => {
  const f = useCurrentFrame();
  const L = useLayout();
  const u = L.unit;
  const clamp = {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  } as const;
  const pop = (at: number) =>
    interpolate(f, [at, at + 12], [0, 1], {
      ...clamp,
      easing: Easing.bezier(0.34, 1.56, 0.64, 1),
    });
  const charH = L.vertical ? L.H * 0.3 : L.H * 0.46;
  const groundY = L.vertical ? L.H * 0.78 : L.H * 0.86;
  const dogX = L.vertical ? L.W * 0.3 : L.W * 0.38;
  const eggX = L.vertical ? L.W * 0.72 : L.W * 0.63;
  return (
    <AbsoluteFill style={{ background: C.cream, overflow: "hidden" }}>
      <div
        style={{
          position: "absolute",
          left: 0,
          width: L.W,
          top: L.titleY - L.titleSize * 1.15,
          textAlign: "center",
          fontFamily: SANS,
          fontSize: L.subSize * 0.95,
          color: C.inkSoft,
          letterSpacing: "0.3em",
          opacity: interpolate(f, [0, 10], [0, 1], clamp),
        }}
      >
        下一个更新
      </div>
      <Title
        text="奶狗　和　奶蛋"
        x={L.cx}
        y={L.titleY + L.titleSize * 0.15}
        size={L.titleSize * 1.1}
        delay={6}
      />
      <div
        style={{
          position: "absolute",
          inset: 0,
          scale: String(pop(14)),
          transformOrigin: `${dogX}px ${groundY}px`,
        }}
      >
        <Dog x={dogX} y={groundY} size={charH} />
      </div>
      <div
        style={{
          position: "absolute",
          inset: 0,
          scale: String(pop(24)),
          transformOrigin: `${eggX}px ${groundY}px`,
        }}
      >
        <Egg x={eggX} y={groundY} size={charH * 0.72} />
      </div>
      <div
        style={{
          position: "absolute",
          left: 0,
          width: L.W,
          top: groundY + 30 * u,
          textAlign: "center",
          fontFamily: SANS,
          fontSize: L.subSize,
          color: C.ink,
          letterSpacing: "0.2em",
          opacity: interpolate(f, [50, 64], [0, 1], clamp),
        }}
      >
        敬请期待
      </div>
    </AbsoluteFill>
  );
};

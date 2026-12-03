import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { PetClip } from "../components/PetClip";
import { Cursor, Title } from "../components/ui";
import { C, useLayout } from "../theme";

export const FOLLOW_FRAMES = 115;

/** 鼠标往右走，奶蛙侧着身一摇一摆地跟在后面；鼠标停下，它也停下转过来看你。"跟着你走" */
export const Follow: React.FC = () => {
  const f = useCurrentFrame();
  const L = useLayout();
  const u = L.unit;
  const ease = Easing.bezier(0.45, 0, 0.55, 1);
  const curX = (g: number) =>
    interpolate(g, [0, 78], [L.W * 0.2, L.W * 0.8], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: ease,
    });
  const lag = L.W * 0.13;
  // 奶蛙的位置：比鼠标晚 14 帧，再落后一段距离
  const petX = Math.min(curX(f - 14) - lag, L.W * 0.8 - lag);
  const walking = f < 96;
  const step = Math.sin(f * 0.55);
  const curY = L.footY - L.petH * 0.75 + Math.sin(f / 9) * 18 * u;
  return (
    <AbsoluteFill style={{ background: C.cream, overflow: "hidden" }}>
      {walking ? (
        <div
          style={{
            position: "absolute",
            inset: 0,
            rotate: `${step * 4}deg`,
            transformOrigin: `${petX}px ${L.footY}px`,
            translate: `0px ${-Math.abs(step) * 10 * u}px`,
          }}
        >
          <PetClip clip="walk" x={petX} y={L.footY} height={L.petH} frame={0} />
        </div>
      ) : (
        <PetClip
          clip="idle_gaze"
          x={petX}
          y={L.footY}
          height={L.petH}
          frame={0}
        />
      )}
      <Cursor x={curX(f)} y={curY} size={46 * u} />
      <Title
        text="跟着你走"
        x={L.cx}
        y={L.titleY}
        size={L.titleSize}
        delay={4}
      />
    </AbsoluteFill>
  );
};

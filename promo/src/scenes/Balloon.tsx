import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { PetClip } from "../components/PetClip";
import { Cursor, Title } from "../components/ui";
import { C, useLayout } from "../theme";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** 0:38 连点 → 鼓起来 → 变成气球飘走 → "啪" → 从天上掉回来。"别点太多次。" */
export const Balloon: React.FC = () => {
  const f = useCurrentFrame();
  const L = useLayout();
  const u = L.unit;
  const popAt = 92;
  // 0~40 鼓起来（素材 0~59，1.5 倍速），40~92 变成气球往上飘（素材 60~119）
  const rise = interpolate(f, [42, popAt], [0, L.H * 0.62], {
    ...clamp,
    easing: Easing.bezier(0.5, 0, 0.75, 0),
  });
  const sway = f > 40 ? Math.sin(f / 9) * 18 * u : 0;
  const headY = L.footY - L.petH * 0.6 - rise;
  // 破了以后：原味奶蛙从上面掉回来
  const drop = interpolate(f, [popAt + 10, popAt + 30], [-L.H * 0.9, 0], {
    ...clamp,
    easing: Easing.bezier(0.55, 0, 1, 0.45),
  });
  const land = interpolate(
    f,
    [popAt + 30, popAt + 35, popAt + 44],
    [1, 0.86, 1],
    clamp,
  );
  // 连点的光标：跟着素材里每 0.28 秒鼓一次的节奏点
  const clickPhase = (f % 5.6) / 5.6;
  const click =
    f < 40 ? interpolate(clickPhase, [0, 0.2, 0.5], [0, 1, 0], clamp) : 0;
  return (
    <AbsoluteFill style={{ background: C.cream, overflow: "hidden" }}>
      {f < popAt && (
        <PetClip
          clip="balloon"
          x={L.cx + sway}
          y={L.footY - rise}
          height={L.petH * 0.72}
          frame={f < 40 ? f * 1.5 : 60 + (f - 40) * 1.15}
        />
      )}
      {f >= popAt && f < popAt + 22 && (
        // "啪"：一圈金色星星炸开
        <>
          {Array.from({ length: 12 }).map((_, i) => {
            const a = (i / 12) * Math.PI * 2;
            const t = (f - popAt) / 22;
            return (
              <div
                key={i}
                style={{
                  position: "absolute",
                  left: L.cx + Math.cos(a) * t * 220 * u,
                  top: headY + Math.sin(a) * t * 220 * u,
                  fontSize: 46 * u,
                  color: "#F2B92C",
                  opacity: 1 - t,
                  translate: "-50% -50%",
                }}
              >
                ✦
              </div>
            );
          })}
        </>
      )}
      {f >= popAt + 10 && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            scale: `${2 - land} ${land}`,
            transformOrigin: `${L.cx}px ${L.footY}px`,
          }}
        >
          <PetClip
            clip="idle_gaze"
            x={L.cx}
            y={L.footY + drop}
            height={L.petH}
            frame={0}
          />
        </div>
      )}
      {f < 40 && (
        <Cursor
          x={L.cx + L.petH * 0.12}
          y={L.footY - L.petH * 0.5}
          size={46 * u}
          click={click}
        />
      )}
      <Title
        text="别点太多次"
        x={L.cx}
        y={L.titleY}
        size={L.titleSize}
        delay={8}
      />
    </AbsoluteFill>
  );
};

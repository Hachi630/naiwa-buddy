import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { PetClip } from "../components/PetClip";
import { Bubble, Title } from "../components/ui";
import { C, SANS, useLayout } from "../theme";

/** 1:10 回到奶白色：奶蛙挥手。"奶蛙 Naiwa Buddy" "免费开源" + GitHub 地址 */
export const Ending: React.FC<{ duration?: number }> = ({ duration = 150 }) => {
  const f = useCurrentFrame();
  const L = useLayout();
  const u = L.unit;
  const short = duration < 100;
  const petX = L.vertical ? L.cx : L.W * 0.3;
  const petH = L.vertical ? L.petH * 0.8 : L.petH;
  const footY = L.vertical ? L.H * 0.9 : L.footY;
  const tx = L.vertical ? L.cx : L.W * 0.47;
  const ty = L.vertical ? L.H * 0.3 : L.H * 0.4;
  const align = L.vertical ? "center" : "left";
  const mw = L.vertical ? L.W : L.W * 0.5;
  const urlIn = short ? 18 : 46;
  return (
    <AbsoluteFill style={{ background: C.cream, overflow: "hidden" }}>
      <PetClip
        clip="goodbye"
        x={petX}
        y={footY}
        height={petH}
        startAt={short ? 30 : 0}
      />
      {!short && (
        <Bubble
          text="拜拜～下次见！"
          x={petX}
          y={footY - petH * 1.05}
          size={36 * u}
          delay={14}
          out={duration - 20}
        />
      )}
      <Title
        text="奶蛙 Naiwa Buddy"
        x={tx}
        y={ty}
        size={L.titleSize * 1.05}
        delay={short ? 0 : 10}
        align={align}
        maxWidth={mw}
      />
      <Title
        text="免费开源"
        x={tx}
        y={ty + L.titleSize * 1.3}
        size={L.subSize * 1.2}
        delay={short ? 6 : 34}
        align={align}
        serif={false}
        weight={400}
        color={C.inkSoft}
        maxWidth={mw}
      />
      <div
        style={{
          position: "absolute",
          left: L.vertical ? 0 : tx,
          width: L.vertical ? L.W : mw,
          top: ty + L.titleSize * 2.3,
          textAlign: align,
          fontFamily: SANS,
          fontSize: 34 * u,
          color: C.ink,
          opacity: interpolate(f, [urlIn, urlIn + 15], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
        }}
      >
        <span
          style={{
            background: C.creamDeep,
            border: `2px solid ${C.gold}`,
            borderRadius: 999,
            padding: `${10 * u}px ${26 * u}px`,
          }}
        >
          github.com/Hachi630/naiwa-buddy
        </span>
      </div>
    </AbsoluteFill>
  );
};

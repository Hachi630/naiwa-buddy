import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  staticFile,
  useCurrentFrame,
} from "remotion";
import { BouncyImg } from "../components/Bouncy";
import { Title } from "../components/ui";
import { C, SANS, useLayout } from "../theme";

export const NEXTUP_FRAMES = 135;

// 用户给的设定图（都已抠掉白底，在 public/next/）
const DOG_FRONT = { src: "next/dog_front.png", aspect: 677 / 883 };
const DOG_SIDE = { src: "next/dog_side.png", aspect: 623 / 395 };
const EGG = { src: "next/egg_front.png", aspect: 772 / 892 };

// 奶狗侧着身从右边小跑进来，第 ARRIVE 帧到位后转成正面（举爪子、吐舌头）
const ARRIVE = 30;

/** 结尾前预告：下一个更新是奶狗和奶蛋 */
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

  // 侧身小跑：从画面右边外面跑到 dogX
  const sideH = charH * 0.52;
  const sideW = sideH * DOG_SIDE.aspect;
  const runX = interpolate(f, [0, ARRIVE], [L.W + sideW, dogX], {
    ...clamp,
    easing: Easing.bezier(0.2, 0.6, 0.4, 1),
  });
  const trot = Math.sin(f * 0.9);
  const turn = interpolate(f, [ARRIVE, ARRIVE + 10], [0.6, 1], {
    ...clamp,
    easing: Easing.bezier(0.34, 1.56, 0.64, 1),
  });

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
      {f < ARRIVE ? (
        <Img
          src={staticFile(DOG_SIDE.src)}
          style={{
            position: "absolute",
            left: runX - sideW / 2,
            top: groundY - sideH - Math.abs(trot) * 12 * u,
            width: sideW,
            height: sideH,
            rotate: `${trot * 3}deg`,
            transformOrigin: "50% 100%",
          }}
        />
      ) : (
        <div
          style={{
            position: "absolute",
            inset: 0,
            scale: String(turn),
            transformOrigin: `${dogX}px ${groundY}px`,
          }}
        >
          <BouncyImg
            src={DOG_FRONT.src}
            x={dogX}
            y={groundY}
            height={charH}
            aspect={DOG_FRONT.aspect}
            mode="hop"
            offset={-ARRIVE}
          />
        </div>
      )}
      <div
        style={{
          position: "absolute",
          inset: 0,
          scale: String(pop(ARRIVE + 8)),
          transformOrigin: `${eggX}px ${groundY}px`,
        }}
      >
        <BouncyImg
          src={EGG.src}
          x={eggX}
          y={groundY}
          height={charH * 0.72}
          aspect={EGG.aspect}
          mode="egg"
          offset={-ARRIVE - 8}
        />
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
          opacity: interpolate(f, [60, 74], [0, 1], clamp),
        }}
      >
        敬请期待
      </div>
    </AbsoluteFill>
  );
};

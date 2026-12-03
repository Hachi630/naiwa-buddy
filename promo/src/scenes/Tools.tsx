import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { PetClip } from "../components/PetClip";
import { Bubble, Title } from "../components/ui";
import { C, SANS, useLayout } from "../theme";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** 0:44 三格：番茄钟、整点报时、电量提醒。"陪你专注，也提醒你休息。" */
export const Tools: React.FC = () => {
  const f = useCurrentFrame();
  const L = useLayout();
  const u = L.unit;
  const n = 3;
  const cardW = L.vertical ? L.W * 0.84 : L.W * 0.27;
  const cardH = L.vertical ? L.H * 0.21 : L.H * 0.58;
  const gap = L.vertical ? L.H * 0.025 : L.W * 0.03;
  const total = L.vertical ? n * cardH + (n - 1) * gap : n * cardW + (n - 1) * gap;
  const start = L.vertical ? L.H * 0.3 : (L.W - total) / 2;
  const secs = 25 * 60 - Math.floor(f / 30);
  const mm = String(Math.floor(secs / 60)).padStart(2, "0");
  const ss = String(secs % 60).padStart(2, "0");
  const ring = 1 - (f / 30) / 60;
  const cards = [
    { title: "番茄钟", bubble: "专注中，奶蛙不打扰你～", extra: "pomo" },
    { title: "整点报时", bubble: "三点啦！起来喝口水吧～", extra: "clock" },
    { title: "电量提醒", bubble: "电量只剩 15% 了，快去充电！", extra: "battery" },
  ];
  return (
    <AbsoluteFill style={{ background: C.cream, overflow: "hidden" }}>
      <Title text="陪你专注，也提醒你休息。" x={L.cx} y={L.vertical ? L.H * 0.16 : L.H * 0.12} size={L.titleSize * 0.85} delay={6} />
      {cards.map((c, i) => {
        const d = 14 + i * 16;
        const left = L.vertical ? (L.W - cardW) / 2 : start + i * (cardW + gap);
        const top = L.vertical ? start + i * (cardH + gap) : L.H * 0.28;
        const petH = L.vertical ? cardH * 0.8 : cardH * 0.5;
        // 卡片里面用卡片自己的坐标
        const petX = L.vertical ? cardW * 0.2 : cardW / 2;
        const petFoot = L.vertical ? cardH * 0.93 : cardH * 0.95;
        return (
          <div
            key={c.title}
            style={{
              position: "absolute",
              left,
              top,
              width: cardW,
              height: cardH,
              borderRadius: 36 * u,
              background: "#fff",
              boxShadow: "0 18px 50px rgba(120,90,20,0.12)",
              overflow: "hidden",
              opacity: interpolate(f, [d, d + 14], [0, 1], clamp),
              translate: interpolate(f, [d, d + 20], ["0px 40px", "0px 0px"], { ...clamp, easing: Easing.bezier(0.16, 1, 0.3, 1) }),
            }}
          >
            <div style={{ position: "absolute", left: 0, right: 0, top: 26 * u, textAlign: L.vertical ? "right" : "center", paddingRight: L.vertical ? 40 * u : 0, fontFamily: SANS, fontSize: 34 * u, color: C.inkSoft }}>
              {c.title}
            </div>
            {c.extra === "pomo" && (
              <div style={{ position: "absolute", left: L.vertical ? cardW * 0.46 : 0, right: 0, top: L.vertical ? cardH * 0.3 : cardH * 0.14, textAlign: "center" }}>
                <svg width={170 * u} height={170 * u} viewBox="0 0 100 100">
                  <circle cx="50" cy="50" r="42" stroke="#F3E2A8" strokeWidth="8" fill="none" />
                  <circle cx="50" cy="50" r="42" stroke="#E0533D" strokeWidth="8" fill="none" strokeLinecap="round" strokeDasharray={`${264 * ring} 264`} transform="rotate(-90 50 50)" />
                  <text x="50" y="57" textAnchor="middle" fontFamily={SANS} fontSize="20" fill={C.ink}>
                    {mm}:{ss}
                  </text>
                </svg>
              </div>
            )}
            <PetClip clip="idle_gaze" x={petX} y={petFoot} height={petH} frame={0} />
          </div>
        );
      })}
      {cards.map((c, i) => {
        const d = 40 + i * 30;
        const left = L.vertical ? (L.W - cardW) / 2 : start + i * (cardW + gap);
        const top = L.vertical ? start + i * (cardH + gap) : L.H * 0.28;
        const bx = L.vertical ? left + cardW * 0.62 : left + cardW / 2;
        const by = L.vertical ? top + cardH * 0.62 : top + cardH * 0.44;
        if (c.extra === "pomo") return null;     // 番茄钟那格有倒计时圈，不放气泡
        return <Bubble key={c.title} text={c.bubble} x={bx} y={by} size={28 * u} delay={d} />;
      })}
    </AbsoluteFill>
  );
};

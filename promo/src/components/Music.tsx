import { Audio } from "@remotion/media";
import { interpolate, Sequence, staticFile, useVideoConfig } from "remotion";

// 背景音乐：Mixkit《Kidding Around》（Ahjay Stelino），Mixkit Stock Music Free License
export const MUSIC = "audio/music-kidding-around.mp3";

export type MusicSegment = {
  from: number; // 视频第几帧开始
  dur: number; // 放多少帧
  startSec: number; // 从曲子的第几秒开始
  fadeIn?: number; // 淡入多少帧
  fadeOut?: number; // 淡出多少帧
};

/** 背景音乐：分几段放（中间可以留静音），遇到笑声、配音时自动压低 */
export const Music: React.FC<{
  segments: MusicSegment[];
  duck?: [number, number][];
  volume?: number;
}> = ({ segments, duck = [], volume = 0.45 }) => {
  const { fps } = useVideoConfig();
  const duckAt = (g: number) =>
    duck.reduce(
      (v, [a, b]) =>
        Math.min(
          v,
          interpolate(g, [a - 8, a, b, b + 12], [1, 0.3, 0.3, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
        ),
      1,
    );
  return (
    <>
      {segments.map((s) => (
        <Sequence
          key={s.from}
          from={s.from}
          durationInFrames={s.dur}
          layout="none"
          name={`音乐 ${s.startSec}s`}
        >
          <Audio
            src={staticFile(MUSIC)}
            trimBefore={Math.round(s.startSec * fps)}
            volume={(f) => {
              const fi = s.fadeIn ?? 15;
              const fo = s.fadeOut ?? 15;
              const env = Math.min(
                interpolate(f, [0, fi], [0, 1], {
                  extrapolateLeft: "clamp",
                  extrapolateRight: "clamp",
                }),
                interpolate(f, [s.dur - fo, s.dur], [1, 0], {
                  extrapolateLeft: "clamp",
                  extrapolateRight: "clamp",
                }),
              );
              return volume * env * duckAt(s.from + f);
            }}
          />
        </Sequence>
      ))}
    </>
  );
};

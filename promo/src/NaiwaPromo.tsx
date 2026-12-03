import { Series } from "remotion";
import { Balloon } from "./scenes/Balloon";
import { CloseUp } from "./scenes/CloseUp";
import { EatFile } from "./scenes/EatFile";
import { Ending } from "./scenes/Ending";
import { Entrance } from "./scenes/Entrance";
import { EyesFollow } from "./scenes/EyesFollow";
import { Moods } from "./scenes/Moods";
import { OneMoreThing } from "./scenes/OneMoreThing";
import { Opening } from "./scenes/Opening";
import { Outfits } from "./scenes/Outfits";
import { RedNinja } from "./scenes/RedNinja";
import { Tools } from "./scenes/Tools";

/** 横版 75 秒（16:9，30fps = 2250 帧）。每段的长度就是脚本里的时间。 */
export const NaiwaPromo: React.FC = () => (
  <Series>
    <Series.Sequence name="开场" durationInFrames={240}>
      <Opening />
    </Series.Sequence>
    <Series.Sequence name="出场" durationInFrames={150}>
      <Entrance />
    </Series.Sequence>
    <Series.Sequence name="特写" durationInFrames={210}>
      <CloseUp />
    </Series.Sequence>
    <Series.Sequence name="眼珠跟着鼠标" durationInFrames={180}>
      <EyesFollow />
    </Series.Sequence>
    <Series.Sequence name="吃文件" durationInFrames={210}>
      <EatFile />
    </Series.Sequence>
    <Series.Sequence name="换装" durationInFrames={150}>
      <Outfits />
    </Series.Sequence>
    <Series.Sequence name="气球" durationInFrames={180}>
      <Balloon />
    </Series.Sequence>
    <Series.Sequence name="小工具" durationInFrames={240}>
      <Tools />
    </Series.Sequence>
    <Series.Sequence name="撒娇和闹脾气" durationInFrames={180}>
      <Moods />
    </Series.Sequence>
    <Series.Sequence name="还有一件事" durationInFrames={120}>
      <OneMoreThing />
    </Series.Sequence>
    <Series.Sequence name="红衣奶蛙" durationInFrames={240}>
      <RedNinja duration={240} />
    </Series.Sequence>
    <Series.Sequence name="结尾" durationInFrames={150}>
      <Ending duration={150} />
    </Series.Sequence>
  </Series>
);

/** 竖版 30 秒（9:16，900 帧）：出场 → 吃文件 → 换装 → 气球 → 红衣奶蛙 → 结尾卡 */
export const NaiwaPromoVertical: React.FC = () => (
  <Series>
    <Series.Sequence name="出场" durationInFrames={150}>
      <Entrance />
    </Series.Sequence>
    <Series.Sequence name="吃文件" durationInFrames={210}>
      <EatFile />
    </Series.Sequence>
    <Series.Sequence name="换装" durationInFrames={150}>
      <Outfits />
    </Series.Sequence>
    <Series.Sequence name="气球" durationInFrames={180}>
      <Balloon />
    </Series.Sequence>
    <Series.Sequence name="红衣奶蛙" durationInFrames={150}>
      <RedNinja duration={150} />
    </Series.Sequence>
    <Series.Sequence name="结尾" durationInFrames={60}>
      <Ending duration={60} />
    </Series.Sequence>
  </Series>
);

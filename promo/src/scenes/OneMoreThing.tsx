import { AbsoluteFill } from "remotion";
import { Title } from "../components/ui";
import { useLayout } from "../theme";

/** 0:58 全黑，停顿。"还有一件事。" */
export const OneMoreThing: React.FC = () => {
  const L = useLayout();
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Title text="还有一件事。" x={L.cx} y={L.H / 2} size={L.titleSize * 0.9} delay={22} out={104} color="#F5F0E0" />
    </AbsoluteFill>
  );
};

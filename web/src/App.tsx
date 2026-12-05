import { MotionConfig } from "motion/react";

import { Game } from "@/pages/Game";
import { Home } from "@/pages/Home";
import { Podium } from "@/pages/Podium";
import { Room } from "@/pages/Room";

const routes: Record<string, () => React.JSX.Element> = {
  "/": Home,
  "/salon": Room,
  "/partie": Game,
  "/classement": Podium,
};

export function App() {
  const Page = routes[window.location.pathname] ?? Home;
  return (
    <MotionConfig reducedMotion="user">
      <Page />
    </MotionConfig>
  );
}

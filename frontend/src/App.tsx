import { useEffect, useMemo, useState } from "react";

import { AgentChat } from "./features/AgentChat/AgentChat";
import { ReportView } from "./features/ReportView/ReportView";
import { Evaluation } from "./features/Evaluation/Evaluation";
import { Admin } from "./features/Admin/Admin";
import { Login } from "./features/Auth/Login";
import { refreshAccessToken } from "./api/auth";
import { useAuthStore } from "./stores/authStore";

type RouteKey = "chat" | "reports" | "evaluation" | "admin";

function parseRoute(hash: string): RouteKey {
  const key = hash.replace(/^#\/?/, "").trim();
  if (key === "reports") return "reports";
  if (key === "evaluation") return "evaluation";
  if (key === "admin") return "admin";
  return "chat";
}

export default function App() {
  const [route, setRoute] = useState<RouteKey>(() => parseRoute(window.location.hash));
  const accessToken = useAuthStore((state) => state.accessToken);

  useEffect(() => {
    function onHashChange() {
      setRoute(parseRoute(window.location.hash));
    }
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  useEffect(() => {
    refreshAccessToken();
  }, []);

  const onNavigate = (key: string) => {
    window.location.hash = `#/${key}`;
  };

  const page = useMemo(() => {
    if (route === "reports") return <ReportView activeKey={route} onNavigate={onNavigate} />;
    if (route === "evaluation") return <Evaluation activeKey={route} onNavigate={onNavigate} />;
    if (route === "admin") return <Admin activeKey={route} onNavigate={onNavigate} />;
    return <AgentChat activeKey={route} onNavigate={onNavigate} />;
  }, [route]);

  if (!accessToken) {
    return <Login onSuccess={() => refreshAccessToken()} />;
  }

  return page;
}

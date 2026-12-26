import { useEffect, useState } from "react";
import { useWorkspaceData } from "@/hooks/use-workspace-data";

export function useScanNotifications() {
  const { scans, user } = useWorkspaceData();
  const key = `secureguard:read-notifications:${user?.id ?? ""}`;
  const [readIds, setReadIds] = useState<string[]>([]);
  useEffect(() => {
    const refresh = () => {
      try {
        const saved: unknown = JSON.parse(localStorage.getItem(key) || "[]");
        setReadIds(Array.isArray(saved) ? saved.filter((id): id is string => typeof id === "string") : []);
      } catch { setReadIds([]); }
    };
    refresh();
    window.addEventListener("storage", refresh);
    window.addEventListener("secureguard-notifications", refresh);
    return () => { window.removeEventListener("storage", refresh); window.removeEventListener("secureguard-notifications", refresh); };
  }, [key]);
  const notifications = (scans.data ?? []).filter(s => ["completed", "failed"].includes(s.status)).map(scan => ({
    id: scan.id, title: scan.status === "completed" ? "Scan completed" : "Scan failed",
    description: `${scan.project_name || scan.file_name || "Project"} · ${scan.status === "completed" ? `${scan.total_vulns ?? 0} findings` : scan.error_message || "Analysis did not complete"}`,
    type: scan.status === "completed" ? "success" as const : "warning" as const,
    timeAgo: new Date(scan.completed_at || scan.created_at).toLocaleString(), read: readIds.includes(scan.id),
  }));
  const markRead = (id: string) => {
    const next = Array.from(new Set([...readIds, id]));
    localStorage.setItem(key, JSON.stringify(next)); setReadIds(next);
    window.dispatchEvent(new Event("secureguard-notifications"));
  };
  return { notifications, markRead, isLoading: scans.isLoading, error: scans.error };
}

import type { Scan } from "@/components/dashboard/RecentScansTable";

export type TeamRole = "admin" | "developer" | "viewer";

export interface TeamMember {
  id: string;
  name: string;
  initials: string;
  branch: string;
  healthScore: number | null;
  lastScan: string | null;
}

export interface TeamAlert {
  id: string;
  title: string;
  project: string;
  timeAgo: string;
  memberName: string;
  branch: string;
}

export interface Team {
  id: string;
  name: string;
  currentUserRole: TeamRole;
  metrics: {
    totalScans: number;
    criticalVulns: number;
    healthScore: number;
    pendingScans: number;
  };
  members: TeamMember[];
  scans: Scan[];
  alerts: TeamAlert[];
  githubRepo?: string;
  branches?: string[];
}

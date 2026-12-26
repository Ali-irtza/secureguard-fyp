import { useState } from "react";
import { useWorkspaceData } from "@/hooks/use-workspace-data";
import DashboardLayout from "@/components/dashboard/DashboardLayout";
import MetricsRow from "@/components/dashboard/MetricsRow";
import EmptyState from "@/components/dashboard/EmptyState";
import RecentScansTable, { Scan } from "@/components/dashboard/RecentScansTable";
import VulnerabilityChart from "@/components/dashboard/VulnerabilityChart";
import VulnerabilityBarChart from "@/components/dashboard/VulnerabilityBarChart";
import VulnerabilityPieChart from "@/components/dashboard/VulnerabilityPieChart";
import CriticalAlerts from "@/components/dashboard/CriticalAlerts";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

const Dashboard = () => {
  const { scans, teams, projects } = useWorkspaceData();
  const [selectedTeamId, setSelectedTeamId] = useState("all");
  const rawScans = (scans.data ?? []).filter(scan => selectedTeamId === "all" ||
    (projects.data ?? []).some(project => project.id === scan.project_id && project.team_id === selectedTeamId));
  const isTeamView = selectedTeamId !== "all";
  const recentScans: Scan[] = rawScans.slice(0, 5).map(scan => ({
    id: scan.id, projectName: scan.project_name || scan.file_name || "Project",
    date: new Date(scan.created_at), status: scan.status === "completed" ? "completed" : "failed",
    vulnerabilities: scan.severity_counts ?? { critical: 0, high: 0, medium: 0, low: 0 },
  }));
  const metrics = {
    totalScans: rawScans.length,
    criticalVulns: rawScans.reduce((sum, scan) => sum + (scan.severity_counts?.critical ?? 0), 0),
    completedScans: rawScans.filter(scan => scan.status === "completed").length,
  };
  const trend = new Map<string, { date: string; critical: number; high: number; medium: number }>();
  [...rawScans].reverse().filter(scan => scan.status === "completed").forEach(scan => {
    const date = new Date(scan.created_at).toISOString().slice(0, 10);
    const point = trend.get(date) ?? { date, critical: 0, high: 0, medium: 0 };
    point.critical += scan.severity_counts?.critical ?? 0;
    point.high += scan.severity_counts?.high ?? 0;
    point.medium += scan.severity_counts?.medium ?? 0;
    trend.set(date, point);
  });
  const chartData = Array.from(trend.values()).slice(-7);
  const criticalAlerts = rawScans.flatMap(scan => (scan.critical_findings ?? []).map(finding => ({
    id: finding.id, scanId: scan.id, title: finding.cwe_name || finding.cwe_id || finding.type || "Critical finding",
    project: scan.project_name || finding.file_path || "Project", timeAgo: new Date(finding.created_at).toLocaleString(),
  }))).slice(0, 10);
  return (
    <DashboardLayout>
      <div className="space-y-6">
        {/* Page Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl lg:text-3xl font-bold text-foreground">Dashboard</h1>
            <p className="text-muted-foreground mt-1">
              Monitor your security posture at a glance
            </p>
          </div>
        </div>

        {(teams.data ?? []).length > 0 && (
          <Select value={selectedTeamId} onValueChange={setSelectedTeamId}>
            <SelectTrigger className="max-w-sm"><SelectValue placeholder="Filter your scans" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All your scans</SelectItem>
              {(teams.data ?? []).map(team => <SelectItem key={team.id} value={team.id}>{team.name} · your scans</SelectItem>)}
            </SelectContent>
          </Select>
        )}
        {scans.isLoading && <p>Loading your scans…</p>}
        {scans.error && <p role="alert">Could not load your scans. Please try again.</p>}
        {(teams.error || projects.error) && <p role="alert">Could not load workspace filters. Please refresh.</p>}
        <MetricsRow {...metrics} isTeamView={isTeamView} />

        {/* Main Content */}
        {!scans.isLoading && !scans.error && rawScans.length === 0 ? (
          <EmptyState />
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Left Column - 2/3 width */}
            <div className="lg:col-span-2 space-y-6">
              <RecentScansTable
                scans={recentScans}
              />
              {/* Bar Chart and Pie Chart */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <VulnerabilityBarChart data={chartData} />
                <VulnerabilityPieChart data={chartData} />
              </div>
            </div>

            {/* Right Column - 1/3 width */}
            <div className="space-y-6">
              <VulnerabilityChart data={chartData} />
              <CriticalAlerts scanAlerts={criticalAlerts} />
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
};

export default Dashboard;

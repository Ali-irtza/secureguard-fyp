import { useQuery } from "@tanstack/react-query";
import { useCurrentUser } from "@/hooks/use-current-user";
import { getScanHistory } from "@/lib/scans-api";
import { listTeams } from "@/lib/teams-api";
import { listProjects } from "@/lib/projects-api";

export function useWorkspaceData() {
  const { user } = useCurrentUser();
  const options = { enabled: !!user, refetchInterval: 30000 };
  const scans = useQuery({ queryKey: ["scan-history", user?.id], queryFn: getScanHistory, ...options });
  const teams = useQuery({ queryKey: ["workspace-teams", user?.id], queryFn: listTeams, ...options });
  const projects = useQuery({ queryKey: ["workspace-projects", user?.id], queryFn: listProjects, ...options });
  return { scans, teams, projects, user };
}

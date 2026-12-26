import { Link, useNavigate } from "react-router-dom";
import { Shield } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useOnboarding } from "@/hooks/use-onboarding";
export default function Onboarding() {
  const navigate = useNavigate();
  const { completeOnboarding } = useOnboarding();
  const finish = (path: string) => { completeOnboarding(); navigate(path); };
  return <div className="min-h-screen bg-background flex items-center justify-center p-6"><div className="glass-card max-w-xl p-8 space-y-6">
    <Shield className="h-12 w-12 text-primary" /><h1 className="text-3xl font-bold">Welcome to SecureGuard</h1>
    <p>Create a C or C++ project, upload source files or connect a repository, and inspect the findings with their source locations.</p>
    <p className="text-muted-foreground">This deployment uses static analysis. Findings need review and a completed scan does not guarantee secure code.</p>
    <div className="flex gap-3 flex-wrap"><Button onClick={() => finish("/projects")}>Create a Project</Button><Button variant="outline" onClick={() => finish("/dashboard")}>Open Dashboard</Button><Button asChild variant="ghost"><Link to="/help">Read the Guide</Link></Button></div>
  </div></div>;
}

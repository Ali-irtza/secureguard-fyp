import { useState } from "react";
import { Link } from "react-router-dom";
import DashboardLayout from "@/components/dashboard/DashboardLayout";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
const faqs = [
  { question: "How do I run a scan?", answer: "Create a C or C++ project, open New Scan, then upload source files or a ZIP. Files are limited to 5 MiB each, 10 MiB total and 50 files. You can also scan supported files from a connected repository." },
  { question: "What analysis runs?", answer: "The hosted deployment runs Flawfinder and Cppcheck static analysis. AI analysis and automatic code corrections are disabled. Inspect the findings, tool warnings and source locations; a scan cannot prove that code is secure." },
  { question: "Where are my results?", answer: "Scan History lists your saved scans. Open a report to inspect findings or download a PDF. Reports also supports project exports in PDF or CSV. Artifacts can expire; retain downloads you need." },
  { question: "How do I connect a repository?", answer: "Open a project or team and use its repository connection controls. Public repositories can be connected by URL. Private repository access needs a suitable GitHub token or configured GitHub App; signing in with GitHub alone does not grant repository access." },
  { question: "How do teams work?", answer: "Create a team from the Team page. Admins can add existing registered users by email, assign roles and branches, and connect a repository. The dashboard filters your own scan history by team project." },
  { question: "How do API access and notifications work?", answer: "The API accepts a signed-in Supabase user access token as a Bearer token. Personal API-key issuance and email notifications are not implemented. The in-app activity feed shows completed and failed scans; read status is saved in this browser." },
];
export default function Help() {
  const [search, setSearch] = useState("");
  const visible = faqs.filter(faq => `${faq.question} ${faq.answer}`.toLowerCase().includes(search.toLowerCase()));
  return <DashboardLayout><div className="space-y-6 max-w-4xl">
    <h1 className="text-3xl font-bold">Help & Support</h1>
    <Input aria-label="Search help" placeholder="Search help…" value={search} onChange={event => setSearch(event.target.value)} />
    <div className="flex gap-3 flex-wrap"><Button asChild><Link to="/new-scan">Start a Scan</Link></Button>
      <Button asChild variant="outline"><Link to="/contact">Report a Problem</Link></Button>
      <Button asChild variant="outline"><a href="https://github.com/Ali-irtza/secureguard-fyp/tree/dev" target="_blank" rel="noreferrer">Project Documentation</a></Button></div>
    <Accordion type="single" collapsible>{visible.map((faq, index) => <AccordionItem key={faq.question} value={String(index)}>
      <AccordionTrigger>{faq.question}</AccordionTrigger><AccordionContent>{faq.answer}</AccordionContent></AccordionItem>)}</Accordion>
    {!visible.length && <p>No matching help articles.</p>}
  </div></DashboardLayout>;
}

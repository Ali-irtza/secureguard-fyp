-- Align the fresh project with the API's C/C++ language values.
ALTER TABLE public.projects ALTER COLUMN language TYPE text USING
  CASE language::text WHEN 'c' THEN 'C' WHEN 'cpp' THEN 'C++' ELSE language::text END;
ALTER TABLE public.projects ADD CONSTRAINT projects_supported_language
  CHECK (language IS NULL OR language IN ('C', 'C++'));

-- Keep trigger-only elevated code outside the exposed API schema.
CREATE SCHEMA IF NOT EXISTS private;
REVOKE ALL ON SCHEMA private FROM PUBLIC, anon, authenticated;
CREATE OR REPLACE FUNCTION private.handle_new_user()
RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
BEGIN
  INSERT INTO public.profiles(id, full_name, avatar_url, provider)
  VALUES (NEW.id,
    COALESCE(NEW.raw_user_meta_data->>'full_name', NEW.raw_user_meta_data->>'name', split_part(NEW.email,'@',1)),
    COALESCE(NEW.raw_user_meta_data->>'avatar_url', NEW.raw_user_meta_data->>'picture'),
    COALESCE(NEW.raw_app_meta_data->>'provider','email'))
  ON CONFLICT (id) DO NOTHING;
  RETURN NEW;
END;
$$;
REVOKE ALL ON FUNCTION private.handle_new_user() FROM PUBLIC, anon, authenticated;
CREATE OR REPLACE TRIGGER on_auth_user_created AFTER INSERT ON auth.users
FOR EACH ROW EXECUTE FUNCTION private.handle_new_user();
ALTER FUNCTION public.handle_new_user() SECURITY INVOKER;
ALTER FUNCTION public.handle_new_user() SET search_path = '';
REVOKE ALL ON FUNCTION public.handle_new_user() FROM PUBLIC, anon, authenticated;
ALTER FUNCTION public.update_updated_at() SET search_path = '';
ALTER FUNCTION public.set_updated_at() SET search_path = '';

-- Replace recursive/overlapping legacy policies. All writes except profile edits
-- go through the backend, whose services enforce ownership/team roles.
DO $$ DECLARE p record; BEGIN
 FOR p IN SELECT schemaname, tablename, policyname FROM pg_policies
 WHERE schemaname = 'public' AND tablename IN
 ('profiles','teams','team_members','projects','scans','vulnerabilities','reports','alerts','project_files')
 LOOP EXECUTE format('DROP POLICY %I ON %I.%I',p.policyname,p.schemaname,p.tablename); END LOOP;
END $$;
REVOKE ALL ON public.profiles,public.teams,public.team_members,public.projects,public.scans,
 public.vulnerabilities,public.reports,public.alerts,public.project_files FROM anon,authenticated;
GRANT SELECT ON public.profiles,public.team_members,public.scans,public.vulnerabilities,
 public.reports,public.alerts,public.project_files TO authenticated;
GRANT INSERT(id,full_name,avatar_url,bio,provider), UPDATE(full_name,avatar_url,bio) ON public.profiles TO authenticated;
-- Browser callers cannot fetch temporary GitHub OAuth credentials.
DO $$ DECLARE cols text; t text; BEGIN
 FOREACH t IN ARRAY ARRAY['teams','projects'] LOOP
  SELECT string_agg(quote_ident(column_name),',') INTO cols FROM information_schema.columns
   WHERE table_schema='public' AND table_name=t AND column_name <> 'github_oauth_token';
  EXECUTE format('GRANT SELECT (%s) ON public.%I TO authenticated',cols,t);
 END LOOP;
END $$;
GRANT ALL ON ALL TABLES IN SCHEMA public TO service_role;
CREATE POLICY profile_read ON public.profiles FOR SELECT TO authenticated USING ((select auth.uid())=id);
CREATE POLICY profile_insert ON public.profiles FOR INSERT TO authenticated WITH CHECK ((select auth.uid())=id);
CREATE POLICY profile_update ON public.profiles FOR UPDATE TO authenticated USING ((select auth.uid())=id) WITH CHECK ((select auth.uid())=id);
CREATE POLICY membership_read ON public.team_members FOR SELECT TO authenticated USING ((select auth.uid())=user_id);
CREATE POLICY team_read ON public.teams FOR SELECT TO authenticated USING (
 created_by=(select auth.uid()) OR id IN (SELECT team_id FROM public.team_members WHERE user_id=(select auth.uid())));
CREATE POLICY project_read ON public.projects FOR SELECT TO authenticated USING (
 owner_id=(select auth.uid()) OR team_id IN (SELECT team_id FROM public.team_members WHERE user_id=(select auth.uid())));
CREATE POLICY scan_read ON public.scans FOR SELECT TO authenticated USING (user_id=(select auth.uid()));
CREATE POLICY vulnerability_read ON public.vulnerabilities FOR SELECT TO authenticated USING (
 scan_id IN (SELECT id FROM public.scans WHERE user_id=(select auth.uid())));
CREATE POLICY report_read ON public.reports FOR SELECT TO authenticated USING (user_id=(select auth.uid()));
CREATE POLICY alert_read ON public.alerts FOR SELECT TO authenticated USING (user_id=(select auth.uid()));
CREATE POLICY project_file_read ON public.project_files FOR SELECT TO authenticated USING (
 project_id IN (SELECT id FROM public.projects WHERE owner_id=(select auth.uid())
 OR team_id IN (SELECT team_id FROM public.team_members WHERE user_id=(select auth.uid()))));

-- Avoid additional recursive storage policies: backend creates signed downloads.
-- The report policy remains owner-scoped; source bucket has no browser write policy.

export async function hasGithubApp(): Promise<boolean> {
  const response = await fetch(`${import.meta.env.VITE_API_URL}/auth/capabilities`);
  if (!response.ok) throw new Error("Could not check repository connection settings");
  return (await response.json()).github_app === true;
}

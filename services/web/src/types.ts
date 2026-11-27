export type Environment = "dev" | "staging" | "prod";

export interface DeploymentRecord {
  id: string;
  service: string;
  environment: Environment;
  version: string;
  commit_sha: string;
  status: string;
  created_at: string;
}

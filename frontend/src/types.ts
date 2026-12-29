export type KpiStatus = 'en_plan' | 'alerta' | 'critico' | 'sin_datos';
export type DataClassification =
  | 'public_real'
  | 'authorized_business'
  | 'synthetic_demo'
  | 'simulated_scenario';
export type UserRole = 'admin' | 'ejecutivo' | 'operaciones' | 'analista';

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  role_label: string;
  permissions: string[];
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in_minutes: number;
  user: User;
}

export interface AdminUser {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  role_label: string;
  is_active: boolean;
  last_login_at: string | null;
  created_at: string | null;
  password_changed_at: string | null;
}

export interface RoleOption {
  value: UserRole;
  label: string;
}

export interface UsersListResponse {
  items: AdminUser[];
  roles: RoleOption[];
}

export interface DatasetRef {
  code: string;
  name: string;
  classification: DataClassification;
  classification_label: string;
  institution: string;
  source_name: string;
  source_url: string | null;
  period_covered: string | null;
  quality_note: string | null;
  license: string | null;
}

export interface KpiRead {
  code: string;
  name: string;
  description: string | null;
  domain_code: string;
  domain_name: string;
  unit: string | null;
  period_label: string | null;
  value: number | null;
  target_value: number | null;
  assessment_mode: string;
  status: KpiStatus;
  status_label: string;
  status_reason: string;
  attainment_pct: number | null;
  area_code: string | null;
  area_name: string | null;
  installation_code: string | null;
  dataset: DatasetRef | null;
  is_executive: boolean;
  sort_order: number;
}

export interface UnitRead {
  code: string;
  name: string;
  commodity: string;
  mining_method: string;
  country: string;
  region: string | null;
  status: string;
}

export interface DataBanner {
  classification: string;
  classification_label: string;
  message: string;
  as_of: string;
  period_label: string;
}

export interface StatusCounts {
  en_plan: number;
  alerta: number;
  critico: number;
  sin_datos: number;
}

export interface ExecutiveSummary {
  kpi_total: number;
  by_status: StatusCounts;
  domains_with_data: number;
  domains_total: number;
  areas_total: number;
}

export interface BudgetLineRead {
  code: string;
  name: string;
  area_code: string;
  category: 'OPEX' | 'CAPEX';
  approved: number;
  committed: number;
  executed: number;
  available: number;
  execution_pct: number;
  committed_pct: number;
  currency: string;
}

export interface BudgetTotalRead {
  category: 'OPEX' | 'CAPEX';
  approved: number;
  committed: number;
  executed: number;
  available: number;
  execution_pct: number;
  committed_pct: number;
}

export interface DomainHealth {
  code: string;
  name: string;
  status: KpiStatus;
  status_label: string;
  kpi_count: number;
  counts: StatusCounts;
  top_issues: KpiRead[];
}

export interface ProjectSummary {
  total: number;
  budget: number;
  actual_cost: number;
  weighted_spi: number | null;
  weighted_cpi: number | null;
  deviations_over_5pp: number;
}

export interface ProjectRead {
  code: string;
  name: string;
  description: string | null;
  status: string;
  budget: number;
  actual_cost: number;
  planned_progress_pct: number;
  actual_progress_pct: number;
  schedule_variance_pp: number;
  spi: number | null;
  cpi: number | null;
  planned_start: string;
  planned_end: string;
}

export interface MaterialRead {
  code: string;
  name: string;
  category: string;
  unit: string;
  stock_quantity: number;
  reorder_point: number;
  unit_cost: number;
  lead_time_days: number;
  criticality: string;
  is_critical: boolean;
  stock_status: 'bajo_minimo' | 'en_riesgo' | 'normal';
  stock_status_label: string;
  stock_cover_ratio: number | null;
}

export interface ContractRead {
  code: string;
  name: string;
  supplier_name: string;
  category: string;
  amount: number;
  currency: string;
  start_date: string;
  end_date: string;
  status: string;
  days_to_expiry: number;
  expiry_status: 'vencido' | 'por_vencer' | 'vigente';
  expiry_label: string;
}

export interface ExecutiveOverview {
  as_of: string;
  unit: UnitRead;
  banner: DataBanner;
  summary: ExecutiveSummary;
  kpis: KpiRead[];
  alerts: KpiRead[];
  budget_totals: BudgetTotalRead[];
  budget_lines: BudgetLineRead[];
  domain_health: DomainHealth[];
  project_summary: ProjectSummary;
  projects: ProjectRead[];
  critical_materials: MaterialRead[];
  expiring_contracts: ContractRead[];
}

export interface AreaBasic {
  code: string;
  name: string;
  domain_code: string;
  domain_name: string;
  parent_code: string | null;
  owner_role: string | null;
  description: string | null;
}

export interface AreaNode extends AreaBasic {
  status: KpiStatus;
  status_label: string;
  kpi_count: number;
  has_data: boolean;
  children: AreaNode[];
}

export interface DomainInventario {
  code: string;
  name: string;
  description: string | null;
  status: KpiStatus;
  status_label: string;
  area_count: number;
  areas: AreaNode[];
}

export interface AreaInventoryResponse {
  total_areas: number;
  total_domains: number;
  domains: DomainInventario[];
}

export interface InstallationSummary {
  code: string;
  name: string;
  description: string | null;
  installation_type: string;
  model_key: string;
  area_code: string;
  area_name: string;
  local_x: number;
  local_y: number;
  local_z: number;
  rotation_y: number;
  scale: number;
  layers: string[];
  status: string;
  status_label: string;
  status_kind: KpiStatus;
}

export interface AssetRead {
  code: string;
  name: string;
  asset_type: string;
  status: string;
  status_label: string;
  criticality: string;
  availability_pct: number | null;
  operating_hours_ytd: number | null;
  maintenance_cost_ytd: number | null;
  mtbf_hours: number | null;
  mttr_hours: number | null;
  dataset: DatasetRef | null;
}

export interface IncidentRead {
  code: string;
  incident_date: string;
  incident_type: string;
  incident_type_label: string;
  severity: string;
  description: string;
  status: string;
}

export interface ProcessStageBrief {
  code: string;
  name: string;
  sequence: number;
}

export interface AreaDetailResponse {
  area: AreaBasic;
  path: AreaBasic[];
  status: KpiStatus;
  status_label: string;
  children: AreaNode[];
  kpis: KpiRead[];
  budget_lines: BudgetLineRead[];
  installations: InstallationSummary[];
  assets: AssetRead[];
  materials: MaterialRead[];
  contracts: ContractRead[];
  projects: ProjectRead[];
  incidents: IncidentRead[];
  process_stages: ProcessStageBrief[];
  datasets: DatasetRef[];
}

export interface LayerRead {
  code: string;
  name: string;
  kind: 'physical' | 'insight';
  color: string;
  description: string | null;
  sort_order: number;
}

export interface CameraHome {
  position: number[];
  target: number[];
  fov: number;
}

export interface SceneResponse {
  scene_code: string;
  scene_name: string;
  unit_code: string;
  unit_name: string;
  commodity: string;
  mining_method: string;
  as_of: string;
  data_banner: string;
  camera_home: CameraHome;
  layers: LayerRead[];
  installations: InstallationSummary[];
}

export interface InstallationDetail {
  installation: InstallationSummary;
  area_code: string;
  area_name: string;
  area_domain_code: string;
  layers: LayerRead[];
  kpis: KpiRead[];
  assets: AssetRead[];
  materials: MaterialRead[];
  contracts: ContractRead[];
  projects: ProjectRead[];
  incidents: IncidentRead[];
  datasets: DatasetRef[];
  data_available: boolean;
  availability_note: string;
}

export interface StageRead {
  code: string;
  name: string;
  sequence: number;
  short_description: string;
  area_code: string;
  area_name: string;
  installation_code: string | null;
  inputs: string[];
  outputs: string[];
  resources: string[];
  processes: string[];
  systems: string[];
  dependencies: string[];
  risks: string[];
  cost_driver: string | null;
}

export interface FlowRead {
  flow_type: string;
  from_stage_code: string;
  to_stage_code: string;
  label: string;
  description: string | null;
}

export interface TransversalFlowRead {
  flow_type: string;
  actor_name: string | null;
  label: string;
  description: string | null;
}

export interface ValueChainResponse {
  as_of: string;
  unit_name: string;
  commodity: string;
  mining_method: string;
  banner: string;
  stages: StageRead[];
  flows: FlowRead[];
  transversal_flows: TransversalFlowRead[];
}

export interface SourceRead {
  code: string;
  name: string;
  institution: string;
  url: string | null;
  license: string | null;
  access_notes: string | null;
  is_official: boolean;
  connector_status: string;
  last_verified_at: string | null;
  dataset_count: number;
}

export interface DatasetRead extends DatasetRef {
  description: string | null;
  publication_date: string | null;
  download_date: string | null;
  transformations: string | null;
  observation_count: number;
}

export interface GovernanceSummary {
  source_count: number;
  dataset_count: number;
  public_real_datasets: number;
  authorized_business_datasets: number;
  synthetic_demo_datasets: number;
  simulated_scenario_datasets: number;
}

export interface GovernanceOverview {
  summary: GovernanceSummary;
  sources: SourceRead[];
  datasets: DatasetRead[];
  policy_notes: string[];
}

export interface SearchResult {
  type: 'area' | 'installation' | 'kpi' | 'asset' | 'project' | 'contract' | 'employee' | 'process';
  code: string;
  title: string;
  subtitle: string;
  href: string;
}

export interface SearchResponse {
  query: string;
  results: SearchResult[];
}

export interface HealthResponse {
  status: string;
  database: string;
  version: string;
  environment: string;
}


export type EmployeeStatus = 'activo' | 'licencia' | 'cesado';

export interface EmployeeRead {
  code: string;
  full_name: string;
  position: string;
  email: string;
  gerencia_code: string;
  gerencia_name: string;
  area_code: string | null;
  area_name: string | null;
  manager_code: string | null;
  manager_name: string | null;
  status: EmployeeStatus;
  status_label: string;
  work_center: string;
  hire_date: string | null;
  direct_reports_count: number;
}

export interface EmployeeNode extends EmployeeRead {
  children: EmployeeNode[];
}

export interface GerenciaSummary {
  code: string;
  name: string;
  short_name: string;
  description: string | null;
  mission: string | null;
  headcount: number;
  active_headcount: number;
  area_count: number;
  manager: EmployeeRead | null;
}

export interface OrgChartResponse {
  classification: 'synthetic_demo';
  classification_label: string;
  as_of: string;
  unit_code: string;
  unit_name: string;
  total_employees: number;
  active_employees: number;
  total_gerencias: number;
  selected_gerencia_code: string | null;
  gerencias: GerenciaSummary[];
  roots: EmployeeNode[];
  banner: string;
}

export interface EmployeeListResponse {
  classification: 'synthetic_demo';
  classification_label: string;
  total: number;
  filtered_total: number;
  limit: number;
  offset: number;
  items: EmployeeRead[];
}

export interface EmployeeDetailResponse {
  classification: 'synthetic_demo';
  classification_label: string;
  employee: EmployeeRead;
  manager: EmployeeRead | null;
  direct_reports: EmployeeRead[];
}

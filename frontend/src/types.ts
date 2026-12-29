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
  parent_code: string | null;
  level: number;
  gerencia_code: string | null;
  gerencia_name: string | null;
  model_asset_url: string | null;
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
  gerencias: GerenciaBrief[];
  installations: InstallationSummary[];
}

export interface GerenciaBrief {
  code: string;
  name: string;
  short_name: string | null;
  installation_count: number;
}

export interface BreadcrumbItem {
  level: number;
  kind: 'unit' | 'installation';
  code: string;
  name: string;
  installation_code: string | null;
  status_kind: KpiStatus | null;
}

export interface WorkOrderRead {
  code: string;
  title: string;
  asset_code: string | null;
  asset_name: string | null;
  area_code: string | null;
  work_type: string;
  work_type_label: string;
  priority: string;
  status: string;
  status_label: string;
  scheduled_date: string;
  completed_date: string | null;
  cost_usd: number;
  is_overdue: boolean;
}

export interface MaintenanceSummary {
  last_completed: WorkOrderRead | null;
  next_scheduled: WorkOrderRead | null;
  open_count: number;
  overdue_count: number;
  total_count: number;
}

export interface PurchaseOrderRead {
  code: string;
  description: string;
  supplier_name: string | null;
  material_code: string | null;
  material_name: string | null;
  quantity: number;
  unit: string | null;
  total_amount: number;
  currency: string;
  issue_date: string;
  expected_date: string;
  expected_label: string;
  status: string;
  status_label: string;
}

export interface SupplySummary {
  materials_total: number;
  materials_low_stock: number;
  materials_at_risk: number;
  critical_materials_total: number;
  pending_orders_count: number;
  pending_orders_amount_usd: number;
  pending_requests_count: number;
  purchase_orders: PurchaseOrderRead[];
}

export interface ProcessStageLink {
  code: string;
  name: string;
  sequence: number;
}

export interface InstallationDetail {
  installation: InstallationSummary;
  area_code: string;
  area_name: string;
  area_domain_code: string;
  breadcrumb: BreadcrumbItem[];
  children: InstallationSummary[];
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
  responsible: EmployeeRead | null;
  gerencia_manager: EmployeeRead | null;
  process_stages: ProcessStageLink[];
  maintenance: MaintenanceSummary;
  supply: SupplySummary;
}

export interface StageRead {
  code: string;
  name: string;
  sequence: number;
  short_description: string;
  area_code: string;
  area_name: string;
  gerencia_code?: string | null;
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

export type EtlFormat = 'csv' | 'json' | 'xlsx';

export interface EtlIssue {
  row: number;
  field: string;
  severity: 'error' | 'warning' | string;
  message: string;
}

export interface EtlReport {
  connector_code: string;
  source_code: string;
  format: EtlFormat;
  checksum_sha256: string;
  row_count: number;
  valid_row_count: number;
  error_count: number;
  warning_count: number;
  rejected_rows: number;
  duplicate_rows: number;
  valid: boolean;
  periods: string[];
  commodities: string[];
  issues: EtlIssue[];
  transformations: string;
}

export interface EtlConnectorRead {
  code: string;
  source_code: string;
  name: string;
  description: string;
  expected_columns: string[];
  default_classification: string;
  connector_status: string;
  last_verified_at: string | null;
}

export interface IntegrationAdapter {
  code: string;
  name: string;
  category: string;
  source_system: string;
  protocol: string;
  status: 'stub' | string;
  status_label: string;
  description: string;
  capabilities: string[];
  required_config: string[];
  notes: string;
}

export interface IntegrationAdaptersResponse {
  adapters: IntegrationAdapter[];
  note: string;
}

export interface ImportJobRead {
  code: string;
  source_system: string;
  dataset_code: string | null;
  file_name: string;
  status: string;
  rows_total: number;
  rows_loaded: number;
  rows_duplicated: number;
  rows_rejected: number;
  started_at: string | null;
  finished_at: string | null;
  created_by: string;
  error_summary: string | null;
  quality_note: string | null;
}

export interface DataCenterSummary {
  imports_total: number;
  rows_total: number;
  rows_loaded: number;
  rows_duplicated: number;
  rows_rejected: number;
  load_rate_pct: number | null;
  completed_imports: number;
  imports_with_issues: number;
  last_import_at: string | null;
}

export interface DataCenterOverview {
  summary: DataCenterSummary;
  import_jobs: ImportJobRead[];
}

export interface EtlIngestResponse {
  dataset_code: string;
  classification: string;
  period_covered: string | null;
  source_code: string;
  connector_status: string;
  records_persisted: number;
  import_job_code: string;
  file_name: string;
  format: EtlFormat;
  report: EtlReport;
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

export interface OperationsSummary {
  production_days: number;
  latest_processed_tpd: number | null;
  latest_recovery_pct: number | null;
  latest_unit_cost_usd_lb: number | null;
  total_mined_tonnes: number;
  total_processed_tonnes: number;
  total_concentrate_tonnes: number;
  total_copper_fine_tonnes: number;
  work_orders_total: number;
  work_orders_open: number;
  work_orders_overdue: number;
  suppliers_total: number;
  purchase_requests_total: number;
  purchase_orders_total: number;
  purchase_orders_committed_usd: number;
  customers_total: number;
  shipments_total: number;
  shipments_delivered: number;
  sales_revenue_usd: number;
  environmental_records: number;
  environmental_non_compliant: number;
  safety_actions_total: number;
  safety_actions_open: number;
  latest_headcount: number;
  latest_active_headcount: number;
  trainings_total: number;
  milestones_total: number;
  milestones_completed: number;
  milestones_overdue: number;
  import_jobs_total: number;
  import_rows_loaded: number;
  import_rows_rejected: number;
  import_rows_duplicated: number;
}

export interface MonthlyProductionPoint {
  month: string;
  label: string;
  days: number;
  mined_tonnes: number;
  processed_tonnes: number;
  processed_tpd: number;
  concentrate_tonnes: number;
  copper_fine_tonnes: number;
  recovery_pct: number;
  head_grade_pct: number;
  energy_kwh: number;
  water_m3: number;
  energy_kwh_per_t: number | null;
  water_m3_per_t: number | null;
  unit_cost_usd_lb: number;
}

export interface WorkOrderItem {
  code: string;
  asset_code: string | null;
  asset_name: string | null;
  area_code: string | null;
  title: string;
  work_type: string;
  priority: string;
  status: string;
  scheduled_date: string;
  completed_date: string | null;
  cost_usd: number;
}

export interface SupplierItem {
  code: string;
  name: string;
  category: string;
  country: string;
  rating: number;
  is_critical: boolean;
  status: string;
}

export interface PurchaseOrderItem {
  code: string;
  supplier_code: string | null;
  supplier_name: string | null;
  area_code: string | null;
  description: string;
  quantity: number;
  total_amount: number;
  currency: string;
  issue_date: string;
  expected_date: string;
  status: string;
}

export interface PurchaseRequestItem {
  code: string;
  area_code: string | null;
  requester_name: string;
  description: string;
  estimated_amount: number;
  required_date: string;
  priority: string;
  status: string;
}

export interface ShipmentItem {
  code: string;
  customer_code: string | null;
  customer_name: string | null;
  product: string;
  quantity_dry_tonnes: number;
  copper_grade_pct: number;
  destination_port: string;
  departure_date: string;
  arrival_date: string | null;
  status: string;
}

export interface SaleItem {
  code: string;
  customer_code: string | null;
  shipment_code: string | null;
  sale_date: string;
  product: string;
  quantity_tonnes: number;
  price_usd_per_tonne: number;
  revenue_usd: number;
  currency: string;
  status: string;
}

export interface EnvironmentalMonitoringItem {
  code: string;
  station_name: string;
  station_type: string;
  area_code: string | null;
  monitoring_date: string;
  parameter: string;
  value: number;
  unit: string;
  regulatory_limit: number | null;
  compliance: string;
}

export interface ResourceConsumptionItem {
  code: string;
  area_code: string | null;
  period_label: string;
  resource_type: string;
  quantity: number;
  unit: string;
  cost_usd: number | null;
  intensity_per_tonne: number | null;
}

export interface SafetyActionItem {
  code: string;
  area_code: string | null;
  title: string;
  action_type: string;
  priority: string;
  owner_name: string;
  due_date: string;
  status: string;
  completion_pct: number;
}

export interface HeadcountItem {
  gerencia_code: string;
  gerencia_name: string;
  period_label: string;
  headcount: number;
  active_headcount: number;
  absenteeism_pct: number;
  overtime_hours: number;
}

export interface TrainingItem {
  code: string;
  title: string;
  training_type: string;
  gerencia_code: string;
  gerencia_name: string;
  start_date: string;
  end_date: string;
  hours: number;
  participants: number;
  completion_pct: number;
  status: string;
}

export interface MilestoneItem {
  code: string;
  project_code: string | null;
  project_name: string | null;
  name: string;
  due_date: string;
  actual_date: string | null;
  planned_weight_pct: number;
  completion_pct: number;
  status: string;
  owner_role: string | null;
}

export interface ImportJobItem {
  code: string;
  source_system: string;
  dataset_code: string | null;
  file_name: string;
  status: string;
  rows_total: number;
  rows_loaded: number;
  rows_duplicated: number;
  rows_rejected: number;
  started_at: string | null;
  created_by: string;
  error_summary: string | null;
}

export interface OperationsOverview {
  classification: 'synthetic_demo';
  classification_label: string;
  as_of: string;
  unit_code: string;
  unit_name: string;
  banner: string;
  summary: OperationsSummary;
  monthly_production: MonthlyProductionPoint[];
  work_orders: {
    total: number;
    by_status: Record<string, number>;
    by_type: Record<string, number>;
    items: WorkOrderItem[];
  };
  supply: {
    suppliers: SupplierItem[];
    purchase_requests: PurchaseRequestItem[];
    purchase_orders: PurchaseOrderItem[];
  };
  commercial: {
    customers: Array<{ code: string; name: string; segment: string; country: string; status: string }>;
    shipments: ShipmentItem[];
    sales: SaleItem[];
  };
  hse: {
    monitoring: EnvironmentalMonitoringItem[];
    compliance_counts: Record<string, number>;
    resource_consumption: ResourceConsumptionItem[];
    safety_actions: SafetyActionItem[];
  };
  hr: {
    latest_period_label: string | null;
    latest_headcount: HeadcountItem[];
    trainings: TrainingItem[];
    attendance_metrics: Array<{ code: string; period_label: string; gerencia_code: string; absenteeism_pct: number }>;
  };
  projects: { milestones: MilestoneItem[] };
  governance: { import_jobs: ImportJobItem[] };
}

export interface KpiSeriesPoint {
  period_label: string;
  period_start: string;
  period_end: string;
  value: number | null;
}

export interface KpiSeries {
  code: string;
  name: string;
  unit: string | null;
  domain_code: string;
  assessment_mode: string;
  target_value: number | null;
  points: KpiSeriesPoint[];
}

export interface OperationsSeriesResponse {
  classification: 'synthetic_demo';
  classification_label: string;
  as_of: string;
  months: number;
  periods: Array<{ period_start: string; period_end: string; period_label: string }>;
  series: KpiSeries[];
}

export interface ControlMonthOption {
  value: string;
  label: string;
}

export interface ControlPeriodInfo {
  start: string;
  end: string;
  label: string;
  start_date: string;
  end_date: string;
  months: string[];
}

export interface ControlComparisonInfo {
  start: string;
  end: string;
  label: string;
  available: boolean;
  reason: string | null;
}

export interface ControlCenterCard {
  code: string;
  label: string;
  unit: string | null;
  value: number | null;
  previous_value: number | null;
  delta_abs: number | null;
  delta_pct: number | null;
  better: 'higher' | 'lower';
  status: 'mejora' | 'deterioro' | 'sin_cambio' | 'sin_datos';
  detail: string | null;
}

export interface ControlTrendPoint {
  month: string;
  label: string;
  value: number | null;
}

export interface ControlTrendMetric {
  code: string;
  label: string;
  unit: string | null;
  better: 'higher' | 'lower';
  points: ControlTrendPoint[];
}

export interface ControlDailyPoint {
  date: string;
  mined_tonnes: number;
  processed_tonnes: number;
  processed_tpd: number;
  head_grade_pct: number;
  recovery_pct: number;
  copper_fine_tonnes: number;
  concentrate_tonnes: number;
  energy_kwh: number;
  water_m3: number;
  unit_cost_usd_lb: number;
}

export interface ControlMonthlyPoint {
  month: string;
  label: string;
  days: number;
  mined_tonnes: number;
  processed_tonnes: number;
  processed_tpd: number;
  copper_fine_tonnes: number;
  concentrate_tonnes: number;
  head_grade_pct: number;
  recovery_pct: number;
  energy_kwh: number;
  water_m3: number;
  energy_kwh_per_t: number | null;
  water_m3_per_t: number | null;
  active_headcount: number | null;
  lost_time_accidents: number;
  total_incidents: number;
}

export interface ControlManagementRow {
  gerencia_code: string;
  gerencia_name: string;
  headcount: number;
  active_headcount: number;
  absenteeism_pct: number | null;
  overtime_hours: number | null;
  new_hires: number;
  terminations: number;
  incidents: number;
  lost_time_accidents: number;
  safety_actions_open: number;
}

export interface ControlCenterResponse {
  classification: 'synthetic_demo';
  classification_label: string;
  as_of: string;
  banner: string;
  filters: {
    available_periods: ControlMonthOption[];
    default_start: string;
    default_end: string;
    selected_start: string;
    selected_end: string;
    compare_start: string | null;
    compare_end: string | null;
  };
  period: ControlPeriodInfo;
  comparison: ControlComparisonInfo;
  cards: ControlCenterCard[];
  trends: ControlTrendMetric[];
  daily_production: ControlDailyPoint[];
  monthly_production: ControlMonthlyPoint[];
  management_summary: ControlManagementRow[];
}

export interface GerenciaSummaryTile {
  label: string;
  value: string;
  hint: string | null;
  accent: string | null;
}

export interface GerenciaChartSeries {
  name: string;
  values: Array<number | null>;
  unit: string | null;
}

export interface GerenciaChartBlock {
  key: string;
  title: string;
  subtitle: string | null;
  chart_type: 'line' | 'bar' | 'donut';
  categories: string[];
  series: GerenciaChartSeries[];
}

export interface GerenciaTableColumn {
  key: string;
  label: string;
  align: 'left' | 'right';
}

export interface GerenciaTableBlock {
  key: string;
  title: string;
  subtitle: string | null;
  columns: GerenciaTableColumn[];
  rows: Array<Record<string, string>>;
}

export interface GerenciaModuleBrief {
  code: string;
  name: string;
  short_name: string;
  description: string | null;
  mission: string | null;
  sort_order: number;
  headcount: number;
  active_headcount: number;
  area_count: number;
  kpi_count: number;
  status: KpiStatus;
  status_label: string;
}

export interface GerenciaListResponse {
  classification: 'synthetic_demo';
  classification_label: string;
  banner: string;
  as_of: string;
  unit_code: string;
  unit_name: string;
  modules: GerenciaModuleBrief[];
}

export interface GerenciaHeader {
  code: string;
  name: string;
  short_name: string;
  description: string | null;
  mission: string | null;
  manager: EmployeeRead | null;
  headcount: number;
  active_headcount: number;
  area_count: number;
}

export interface GerenciaModuleResponse {
  classification: 'synthetic_demo';
  classification_label: string;
  banner: string;
  as_of: string;
  unit_code: string;
  unit_name: string;
  gerencia: GerenciaHeader;
  status: KpiStatus;
  status_label: string;
  summary: GerenciaSummaryTile[];
  kpis: KpiRead[];
  charts: GerenciaChartBlock[];
  tables: GerenciaTableBlock[];
  areas: AreaBasic[];
  datasets: DatasetRef[];
  meta: Record<string, unknown> | null;
}

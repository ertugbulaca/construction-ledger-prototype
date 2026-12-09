export interface Permissions {
  viewPrices: boolean;
  addExpense: boolean;
  viewBankBalance: boolean;
  manageUsers: boolean;
  editApartments: boolean;
}

export interface User {
  id: number;
  name: string;
  email: string;
  role: string;
  status: 'Aktif' | 'Pasif' | string;
  is_root_admin: boolean;
  last_login_at: string | null;
  permissions: Permissions;
}

export interface MonthlyCashflowPoint {
  month_key: string;
  month_label: string;
  total_in: number;
  total_out: number;
  net: number;
}

export interface SiteFinancialSummary {
  total_in: number;
  total_out: number;
  net_balance: number;
  in_count: number;
  out_count: number;
  total_transactions: number;
  active_contracts: number;
  total_apartments: number;
  monthly_cashflow: MonthlyCashflowPoint[];
}

export interface Site {
  id: number;
  name: string;
  display_label: string | null;
  parcel_info: string | null;
  project_type: string;
  location: string | null;
  start_date: string | null;
  manager_name: string | null;
  bank_name: string;
  bank_branch: string | null;
  account_no: string | null;
  iban: string | null;
  account_title: string;
  status: string;
  notes: string | null;
  created_at: string;
  updated_at: string;
  summary: SiteFinancialSummary | null;
}

export interface Apartment {
  id: number;
  site_id: number;
  floor: string;
  no: number;
  unit_type: string;
  facade: string;
  status: string;
  customer_name: string;
  phone: string | null;
  total_price: number;
  paid_amount: number;
  contract_note: string;
  created_at: string;
  updated_at: string;
}

export interface Transaction {
  id: number;
  site_id: number;
  apartment_id: number | null;
  apartment_no: number | null;
  statement_id: number | null;
  tx_date: string;
  date_display: string;
  direction: 'in' | 'out';
  amount: number;
  counterparty: string;
  category: string;
  description: string;
  source: string;
  created_at: string;
}

export interface PreviewRow {
  row_index: number;
  tx_date: string;
  date_display: string;
  counterparty: string;
  description: string;
  raw_description: string;
  category: string;
  direction: 'in' | 'out';
  amount: number;
  balance_after: number | null;
  apartment_no: number | null;
  dedup_hash: string;
  is_duplicate: boolean;
  duplicate_reason: string | null;
}

export interface StatementPreview {
  statement_id: number;
  original_filename: string;
  file_size: number;
  detected_bank?: string | null;
  account_holder: string | null;
  iban: string | null;
  period_start: string | null;
  period_end: string | null;
  parsed_count: number;
  duplicate_count: number;
  new_count: number;
  total_in_preview: number;
  total_out_preview: number;
  rows: PreviewRow[];
}

export interface StatementCommitResult {
  statement_id: number;
  imported_count: number;
  skipped_duplicates: number;
  total_in_imported: number;
  total_out_imported: number;
  message: string;
}

export interface BankStatementRecord {
  id: number;
  site_id: number;
  original_filename: string;
  file_size: number;
  account_holder: string | null;
  iban: string | null;
  period_start: string | null;
  period_end: string | null;
  parsed_count: number;
  imported_count: number;
  duplicate_count: number;
  status: string;
  uploaded_by_name: string | null;
  created_at: string;
}

export interface Customer {
  name: string;
  apartment_no: number | null;
  floor: string;
  site_name: string;
  status: string;
  total_paid: number;
  contract_total: number;
  note: string;
  phone: string;
}

export interface AuditLogItem {
  id: number;
  site_id: number | null;
  user_name: string;
  action: string;
  entity_type: string;
  entity_id: string | null;
  summary: string;
  details: Record<string, unknown> | null;
  created_at: string;
}

export type TabId = 'dashboard' | 'projects' | 'finance' | 'customers' | 'users' | 'audit';

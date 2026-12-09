import type {
  Apartment,
  AuditLogItem,
  BankStatementRecord,
  Customer,
  Permissions,
  Site,
  StatementCommitResult,
  StatementPreview,
  Transaction,
  User,
} from '../types';

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

let unauthorizedHandler: (() => void) | null = null;

export function setUnauthorizedHandler(fn: (() => void) | null) {
  unauthorizedHandler = fn;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers || {});
  if (!(init.body instanceof FormData) && !headers.has('Content-Type') && init.body) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetch(path, {
    ...init,
    headers,
    credentials: 'include',
  });

  if (res.status === 401) {
    if (unauthorizedHandler && !path.startsWith('/api/auth/login') && !path.startsWith('/api/auth/me')) {
      unauthorizedHandler();
    }
    let detail = 'Oturum açmanız gerekiyor.';
    try {
      const body = await res.json();
      if (body?.detail) detail = body.detail;
    } catch {
      // ignore
    }
    throw new ApiError(401, detail);
  }

  if (!res.ok) {
    let detail = `İstek başarısız oldu (${res.status})`;
    try {
      const body = await res.json();
      if (typeof body?.detail === 'string') {
        detail = body.detail;
      } else if (Array.isArray(body?.detail) && body.detail[0]?.msg) {
        detail = body.detail[0].msg;
      }
    } catch {
      // ignore
    }
    throw new ApiError(res.status, detail);
  }

  if (res.status === 204) {
    return undefined as unknown as T;
  }
  return (await res.json()) as T;
}

export const api = {
  // Auth
  me: () => request<User>('/api/auth/me'),
  login: (email: string, password: string) =>
    request<User>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),
  logout: () => request<{ ok: boolean }>('/api/auth/logout', { method: 'POST' }),
  changePassword: (current_password: string, new_password: string) =>
    request<{ ok: boolean; message: string }>('/api/auth/change-password', {
      method: 'POST',
      body: JSON.stringify({ current_password, new_password }),
    }),

  // Sites
  listSites: () => request<Site[]>('/api/sites'),
  getSite: (siteId: number) => request<Site>(`/api/sites/${siteId}`),
  createSite: (payload: {
    name: string;
    display_label?: string;
    parcel_info?: string;
    project_type?: string;
    location?: string;
    start_date?: string | null;
    manager_name?: string;
    bank_name?: string;
    bank_branch?: string;
    account_no?: string;
    iban?: string;
    account_title?: string;
    status?: string;
    notes?: string;
  }) =>
    request<Site>('/api/sites', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateSite: (siteId: number, payload: Record<string, unknown>) =>
    request<Site>(`/api/sites/${siteId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  deleteSite: (siteId: number) =>
    request<{ ok: boolean; message: string }>(`/api/sites/${siteId}`, {
      method: 'DELETE',
    }),

  // Apartments
  listApartments: (siteId: number) =>
    request<Apartment[]>(`/api/sites/${siteId}/apartments`),
  createApartment: (
    siteId: number,
    payload: {
      floor: string;
      no: number;
      unit_type: string;
      facade: string;
      status: string;
      customer_name: string;
      total_price: number;
      contract_note?: string;
      phone?: string;
    }
  ) =>
    request<Apartment>(`/api/sites/${siteId}/apartments`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateApartment: (
    siteId: number,
    aptId: number,
    payload: {
      floor?: string;
      no?: number;
      unit_type?: string;
      facade?: string;
      status?: string;
      customer_name?: string;
      phone?: string;
      total_price?: number;
      contract_note?: string;
      payment_amount?: number;
      payment_note?: string;
      payment_date?: string;
    }
  ) =>
    request<Apartment>(`/api/sites/${siteId}/apartments/${aptId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  deleteApartment: (siteId: number, aptId: number) =>
    request<{ ok: boolean; message: string }>(`/api/sites/${siteId}/apartments/${aptId}`, {
      method: 'DELETE',
    }),

  // Transactions
  listTransactions: (siteId: number) =>
    request<Transaction[]>(`/api/sites/${siteId}/transactions`),
  createTransaction: (
    siteId: number,
    payload: {
      tx_date: string;
      direction: 'in' | 'out';
      amount: number;
      counterparty: string;
      category: string;
      description: string;
      apartment_no?: number | null;
    }
  ) =>
    request<Transaction>(`/api/sites/${siteId}/transactions`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateTransaction: (
    siteId: number,
    txId: number,
    payload: {
      tx_date?: string;
      direction?: 'in' | 'out';
      amount?: number;
      counterparty?: string;
      category?: string;
      description?: string;
      apartment_no?: number | null;
    }
  ) =>
    request<Transaction>(`/api/sites/${siteId}/transactions/${txId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  deleteTransaction: (siteId: number, txId: number) =>
    request<{ ok: boolean; message: string }>(`/api/sites/${siteId}/transactions/${txId}`, {
      method: 'DELETE',
    }),

  // Bank Statements (PDF Import & Archive)
  listStatements: (siteId: number) =>
    request<BankStatementRecord[]>(`/api/sites/${siteId}/statements`),
  previewStatementPdf: (siteId: number, file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    return request<StatementPreview>(`/api/sites/${siteId}/statements/preview`, {
      method: 'POST',
      body: fd,
    });
  },
  commitStatement: (
    siteId: number,
    statementId: number,
    rows: Array<{
      row_index: number;
      tx_date: string;
      counterparty: string;
      description: string;
      raw_description: string;
      category: string;
      direction: 'in' | 'out';
      amount: number;
      apartment_no: number | null;
      dedup_hash: string;
    }>
  ) =>
    request<StatementCommitResult>(`/api/sites/${siteId}/statements/${statementId}/commit`, {
      method: 'POST',
      body: JSON.stringify({ rows }),
    }),
  deleteStatement: (siteId: number, statementId: number, deleteTransactions = false) =>
    request<{ ok: boolean; deleted_transactions: number; message: string }>(
      `/api/sites/${siteId}/statements/${statementId}?delete_transactions=${deleteTransactions ? 'true' : 'false'}`,
      { method: 'DELETE' }
    ),
  statementDownloadUrl: (siteId: number, statementId: number) =>
    `/api/sites/${siteId}/statements/${statementId}/download`,

  // Customers & Audit Logs
  listCustomers: (siteId: number, search = '') =>
    request<Customer[]>(
      `/api/sites/${siteId}/customers${search ? `?search=${encodeURIComponent(search)}` : ''}`
    ),
  listAuditLogs: (siteId: number) =>
    request<AuditLogItem[]>(`/api/sites/${siteId}/audit-logs`),

  // Users
  listUsers: () => request<User[]>('/api/users'),
  createUser: (payload: {
    name: string;
    email: string;
    password: string;
    role: string;
    permissions: Permissions;
  }) =>
    request<User>('/api/users', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateUser: (
    userId: number,
    payload: {
      name?: string;
      role?: string;
      status?: string;
      password?: string;
      permissions?: Permissions;
    }
  ) =>
    request<User>(`/api/users/${userId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  deleteUser: (userId: number) =>
    request<{ ok: boolean; message: string }>(`/api/users/${userId}`, {
      method: 'DELETE',
    }),
};

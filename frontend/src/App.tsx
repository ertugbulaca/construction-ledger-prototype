import React, { useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  Building2,
  CheckCircle2,
  Edit3,
  History,
  Key,
  Landmark,
  LayoutDashboard,
  Loader2,
  LogOut,
  Menu,
  Plus,
  ShieldCheck,
  Users,
  Wallet,
  X,
} from 'lucide-react';
import { api, ApiError, setUnauthorizedHandler } from './api/client';
import { AuditLogTab } from './components/AuditLogTab';
import { ConfirmModal } from './components/ConfirmModal';
import { CustomersTab } from './components/CustomersTab';
import { DashboardTab } from './components/DashboardTab';
import { FinanceTab } from './components/FinanceTab';
import { LoginScreen } from './components/LoginScreen';
import { ApartmentDetailModal } from './components/modals/ApartmentDetailModal';
import { ChangePasswordModal } from './components/modals/ChangePasswordModal';
import { NewApartmentModal } from './components/modals/NewApartmentModal';
import { NewUserModal } from './components/modals/NewUserModal';
import { PdfImportModal } from './components/modals/PdfImportModal';
import { SiteModal } from './components/modals/SiteModal';
import { TransactionModal } from './components/modals/TransactionModal';
import { ProjectsTab } from './components/ProjectsTab';
import { UsersTab } from './components/UsersTab';
import type {
  Apartment,
  AuditLogItem,
  BankStatementRecord,
  Customer,
  Site,
  TabId,
  Transaction,
  User,
} from './types';
import { formatTL } from './utils/format';

type PendingDelete =
  | { kind: 'site'; item: Site }
  | { kind: 'apartment'; item: Apartment }
  | { kind: 'transaction'; item: Transaction }
  | { kind: 'statement'; item: BankStatementRecord }
  | { kind: 'user'; item: User };

export default function App() {
  // Auth State
  const [authChecking, setAuthChecking] = useState(true);
  const [currentUser, setCurrentUser] = useState<User | null>(null);

  // Navigation & Layout
  const [activeTab, setActiveTab] = useState<TabId>('dashboard');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  // Live Database State
  const [sites, setSites] = useState<Site[]>([]);
  const [selectedSiteId, setSelectedSiteId] = useState<number | null>(null);
  const [apartments, setApartments] = useState<Apartment[]>([]);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [statements, setStatements] = useState<BankStatementRecord[]>([]);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [loadingSiteData, setLoadingSiteData] = useState(false);

  // Modals
  const [selectedApartment, setSelectedApartment] = useState<Apartment | null>(null);
  const [showNewAptModal, setShowNewAptModal] = useState(false);
  const [showTxModal, setShowTxModal] = useState(false);
  const [editingTx, setEditingTx] = useState<Transaction | null>(null);
  const [showPdfModal, setShowPdfModal] = useState(false);
  const [showSiteModal, setShowSiteModal] = useState(false);
  const [editingSite, setEditingSite] = useState<Site | null>(null);
  const [showNewUserModal, setShowNewUserModal] = useState(false);
  const [showPasswordModal, setShowPasswordModal] = useState(false);

  // Delete Confirmation Modal
  const [pendingDelete, setPendingDelete] = useState<PendingDelete | null>(null);
  const [deleteAlsoTransactions, setDeleteAlsoTransactions] = useState(false);
  const [deleting, setDeleting] = useState(false);

  // Toast
  const [toast, setToast] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  const showToast = useCallback((message: string, type: 'success' | 'error' = 'success') => {
    setToast({ type, message });
  }, []);

  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(null), 4000);
    return () => clearTimeout(timer);
  }, [toast]);

  // Global 401 handler -> redirect to LoginScreen
  useEffect(() => {
    setUnauthorizedHandler(() => {
      setCurrentUser(null);
      setSites([]);
      setSelectedSiteId(null);
      showToast('Oturumunuz sonlandı. Lütfen tekrar giriş yapın.', 'error');
    });
    return () => setUnauthorizedHandler(null);
  }, [showToast]);

  // Initial session check on mount
  useEffect(() => {
    let active = true;
    api
      .me()
      .then((user) => {
        if (active) setCurrentUser(user);
      })
      .catch(() => {
        if (active) setCurrentUser(null);
      })
      .finally(() => {
        if (active) setAuthChecking(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const loadSitesAndUsers = useCallback(async (preferredSiteId?: number | null) => {
    const [siteList, userList] = await Promise.all([api.listSites(), api.listUsers()]);
    setSites(siteList);
    setUsers(userList);

    setSelectedSiteId((prev) => {
      const target = preferredSiteId !== undefined ? preferredSiteId : prev;
      if (target && siteList.some((s) => s.id === target)) {
        return target;
      }
      return siteList.length > 0 ? siteList[0].id : null;
    });
  }, []);

  const loadSelectedSiteDetails = useCallback(
    async (siteId: number, user: User) => {
      setLoadingSiteData(true);
      try {
        const canViewBank = user.is_root_admin || user.permissions.viewBankBalance;
        const [apts, txs, custs, logs, stmts] = await Promise.all([
          api.listApartments(siteId),
          api.listTransactions(siteId),
          api.listCustomers(siteId),
          api.listAuditLogs(siteId),
          canViewBank ? api.listStatements(siteId) : Promise.resolve([]),
        ]);
        setApartments(apts);
        setTransactions(txs);
        setCustomers(custs);
        setAuditLogs(logs);
        setStatements(stmts);
      } catch (err) {
        if (err instanceof ApiError && err.status !== 401) {
          showToast(err.message, 'error');
        }
      } finally {
        setLoadingSiteData(false);
      }
    },
    [showToast]
  );

  // Load sites & users when authenticated
  useEffect(() => {
    if (!currentUser) return;
    loadSitesAndUsers().catch((err) => {
      if (err instanceof ApiError && err.status !== 401) {
        showToast(err.message, 'error');
      }
    });
  }, [currentUser, loadSitesAndUsers, showToast]);

  // Load site-isolated data whenever selectedSiteId changes
  useEffect(() => {
    if (!currentUser || !selectedSiteId) {
      setApartments([]);
      setTransactions([]);
      setStatements([]);
      setCustomers([]);
      setAuditLogs([]);
      return;
    }
    loadSelectedSiteDetails(selectedSiteId, currentUser);
  }, [currentUser, selectedSiteId, loadSelectedSiteDetails]);

  const refreshAllForSite = useCallback(
    async (siteId: number) => {
      if (!currentUser) return;
      await Promise.all([
        loadSitesAndUsers(siteId),
        loadSelectedSiteDetails(siteId, currentUser),
      ]);
    },
    [currentUser, loadSitesAndUsers, loadSelectedSiteDetails]
  );

  const handleLogout = async () => {
    try {
      await api.logout();
    } finally {
      setCurrentUser(null);
      setSites([]);
      setSelectedSiteId(null);
      setActiveTab('dashboard');
    }
  };

  if (authChecking) {
    return (
      <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center gap-3 text-slate-300">
        <Loader2 className="w-8 h-8 text-emerald-500 animate-spin" />
        <div className="text-xs font-medium">Güvenli oturum doğrulanıyor...</div>
      </div>
    );
  }

  if (!currentUser) {
    return <LoginScreen onSuccess={(user) => setCurrentUser(user)} />;
  }

  const activeSite = sites.find((s) => s.id === selectedSiteId) || null;
  const perms = currentUser.permissions;
  const canEdit = currentUser.is_root_admin || perms.editApartments;
  const canAddExpense = currentUser.is_root_admin || perms.addExpense;
  const canViewBankBalance = currentUser.is_root_admin || perms.viewBankBalance;
  const canViewPrices = currentUser.is_root_admin || perms.viewPrices;

  // Mutation Handlers
  const handleSaveSite = async (payload: Record<string, unknown>, siteId?: number) => {
    try {
      if (siteId) {
        const updated = await api.updateSite(siteId, payload);
        await refreshAllForSite(updated.id);
        showToast(`'${updated.name}' şantiye bilgileri güncellendi.`);
      } else {
        const created = await api.createSite(payload as Parameters<typeof api.createSite>[0]);
        await loadSitesAndUsers(created.id);
        showToast(`Yeni şantiye oluşturuldu: ${created.name}`);
      }
    } catch (err) {
      showToast(err instanceof ApiError ? err.message : 'Şantiye kaydedilemedi.', 'error');
      throw err;
    }
  };

  const handleCreateApartment = async (
    payload: Parameters<typeof api.createApartment>[1]
  ) => {
    if (!activeSite) return;
    try {
      const created = await api.createApartment(activeSite.id, payload);
      await refreshAllForSite(activeSite.id);
      showToast(`Daire ${created.no} (${created.floor}) şantiye planına eklendi.`);
    } catch (err) {
      showToast(err instanceof ApiError ? err.message : 'Daire eklenemedi.', 'error');
      throw err;
    }
  };

  const handleUpdateApartment = async (
    aptId: number,
    payload: Parameters<typeof api.updateApartment>[2]
  ) => {
    if (!activeSite) return;
    try {
      const updated = await api.updateApartment(activeSite.id, aptId, payload);
      setSelectedApartment(updated);
      await refreshAllForSite(activeSite.id);
      showToast(
        payload.payment_amount
          ? `Daire ${updated.no} için ${formatTL(payload.payment_amount)} tahsilat işlendi ve kasa bakiyesi güncellendi.`
          : `Daire ${updated.no} bilgileri güncellendi.`
      );
    } catch (err) {
      showToast(err instanceof ApiError ? err.message : 'Daire güncellenemedi.', 'error');
      throw err;
    }
  };

  const handleSaveTransaction = async (
    payload: Parameters<typeof api.createTransaction>[1],
    txId?: number
  ) => {
    if (!activeSite) return;
    try {
      if (txId) {
        await api.updateTransaction(activeSite.id, txId, payload);
        showToast('Finansal hareket güncellendi.');
      } else {
        await api.createTransaction(activeSite.id, payload);
        showToast('Yeni finansal hareket başarıyla kaydedildi.');
      }
      await refreshAllForSite(activeSite.id);
    } catch (err) {
      showToast(err instanceof ApiError ? err.message : 'İşlem kaydedilemedi.', 'error');
      throw err;
    }
  };

  const handleCreateUser = async (payload: Parameters<typeof api.createUser>[0]) => {
    try {
      const created = await api.createUser(payload);
      const userList = await api.listUsers();
      setUsers(userList);
      showToast(`${created.name} kullanıcısı sisteme tanımlandı.`);
    } catch (err) {
      showToast(err instanceof ApiError ? err.message : 'Kullanıcı oluşturulamadı.', 'error');
      throw err;
    }
  };

  const handleToggleUserStatus = async (u: User) => {
    try {
      const nextStatus = u.status === 'Aktif' ? 'Pasif' : 'Aktif';
      await api.updateUser(u.id, { status: nextStatus });
      const userList = await api.listUsers();
      setUsers(userList);
      showToast(`${u.name} erişim durumu '${nextStatus}' olarak güncellendi.`);
    } catch (err) {
      showToast(err instanceof ApiError ? err.message : 'Durum güncellenemedi.', 'error');
    }
  };

  const handleConfirmDelete = async () => {
    if (!pendingDelete) return;
    setDeleting(true);
    try {
      if (pendingDelete.kind === 'site') {
        const res = await api.deleteSite(pendingDelete.item.id);
        setShowSiteModal(false);
        setEditingSite(null);
        await loadSitesAndUsers(null);
        showToast(res.message);
      } else if (pendingDelete.kind === 'apartment' && activeSite) {
        const res = await api.deleteApartment(activeSite.id, pendingDelete.item.id);
        setSelectedApartment(null);
        await refreshAllForSite(activeSite.id);
        showToast(res.message);
      } else if (pendingDelete.kind === 'transaction' && activeSite) {
        const res = await api.deleteTransaction(activeSite.id, pendingDelete.item.id);
        await refreshAllForSite(activeSite.id);
        showToast(res.message);
      } else if (pendingDelete.kind === 'statement' && activeSite) {
        const res = await api.deleteStatement(
          activeSite.id,
          pendingDelete.item.id,
          deleteAlsoTransactions
        );
        await refreshAllForSite(activeSite.id);
        showToast(
          res.deleted_transactions > 0
            ? `${res.message} (${res.deleted_transactions} bağlı işlem geri alındı)`
            : res.message
        );
      } else if (pendingDelete.kind === 'user') {
        const res = await api.deleteUser(pendingDelete.item.id);
        const userList = await api.listUsers();
        setUsers(userList);
        showToast(res.message);
      }
      setPendingDelete(null);
      setDeleteAlsoTransactions(false);
    } catch (err) {
      showToast(err instanceof ApiError ? err.message : 'Silme işlemi başarısız.', 'error');
    } finally {
      setDeleting(false);
    }
  };

  const navItems: Array<{ id: TabId; label: string; icon: React.ComponentType<{ className?: string }> }> = [
    { id: 'dashboard', label: 'Genel Bakış', icon: LayoutDashboard },
    { id: 'projects', label: 'Şantiyeler & Daireler', icon: Building2 },
    { id: 'finance', label: 'Tahsilat & Gider Takibi', icon: Wallet },
    { id: 'customers', label: 'Müşteriler & Hak Sahipleri', icon: Users },
    { id: 'audit', label: 'Değişiklik Geçmişi', icon: History },
    { id: 'users', label: 'Kullanıcılar & Yetkiler', icon: ShieldCheck },
  ];

  const getDeleteModalProps = () => {
    if (!pendingDelete) {
      return { title: '', description: '', extraCheckboxLabel: undefined as string | undefined };
    }
    switch (pendingDelete.kind) {
      case 'site':
        return {
          title: 'Şantiyeyi Kalıcı Olarak Sil',
          description: `'${pendingDelete.item.name}' şantiyesini ve bu şantiyeye bağlı tüm daireleri, finans hareketlerini, arşivlenen PDF dosyalarını ve değişiklik geçmişini kalıcı olarak silmek istediğinize emin misiniz?`,
          extraCheckboxLabel: undefined,
        };
      case 'apartment':
        return {
          title: `Daire ${pendingDelete.item.no} Silinsin mi?`,
          description: `${pendingDelete.item.floor} - Daire ${pendingDelete.item.no} kaydı şantiye planından kalıcı olarak silinecektir. Bu işlem geri alınamaz.`,
          extraCheckboxLabel: undefined,
        };
      case 'transaction':
        return {
          title: 'Finansal İşlemi Sil',
          description: `${pendingDelete.item.date_display} tarihli '${pendingDelete.item.counterparty}' (${pendingDelete.item.direction === 'in' ? '+' : '-'}${formatTL(pendingDelete.item.amount)}) kaydı silinecek ve şantiye bilançosu anlık olarak güncellenecektir.`,
          extraCheckboxLabel: undefined,
        };
      case 'statement':
        return {
          title: 'Arşivlenen PDF Ekstresini Sil',
          description: `'${pendingDelete.item.original_filename}' PDF dosyası şantiye arşivinden kalıcı olarak silinecektir.`,
          extraCheckboxLabel: `Bu PDF'ten aktarılan ${pendingDelete.item.imported_count} finansal işlemi de bilançodan geri al`,
        };
      case 'user':
        return {
          title: 'Kullanıcıyı Sil',
          description: `'${pendingDelete.item.name}' (${pendingDelete.item.email}) kullanıcı hesabını kalıcı olarak silmek istediğinize emin misiniz?`,
          extraCheckboxLabel: undefined,
        };
    }
  };

  const deleteModalProps = getDeleteModalProps();

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800 flex flex-col lg:flex-row font-sans">
      {/* Toast Bildirimi */}
      {toast && (
        <div
          className={`fixed bottom-5 right-5 z-[70] px-5 py-3.5 rounded-xl shadow-2xl border flex items-center gap-3 max-w-md animate-fadeIn ${
            toast.type === 'error'
              ? 'bg-rose-950 text-rose-50 border-rose-700'
              : 'bg-slate-900 text-white border-slate-700'
          }`}
        >
          {toast.type === 'error' ? (
            <AlertCircle className="w-5 h-5 text-rose-400 shrink-0" />
          ) : (
            <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
          )}
          <span className="text-sm font-medium">{toast.message}</span>
        </div>
      )}

      {/* Mobil Üst Bar */}
      <div className="lg:hidden bg-slate-900 text-white px-4 py-3 flex items-center justify-between sticky top-0 z-30 shadow-md">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-lg bg-emerald-600 flex items-center justify-center font-bold text-white shadow-inner">
            <Building2 className="w-5 h-5" />
          </div>
          <div>
            <div className="font-bold text-sm tracking-wide">BUILD LEDGER</div>
            <div className="text-[10px] text-emerald-400 uppercase tracking-wider">
              İnşaat Yönetim Paneli
            </div>
          </div>
        </div>
        <button
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          className="p-2 rounded-lg bg-slate-800 text-slate-200 hover:bg-slate-700"
        >
          {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
        </button>
      </div>

      {/* Sol Yan Menü (Sidebar) */}
      <aside
        className={`${
          mobileMenuOpen ? 'fixed inset-0 z-40 flex' : 'hidden'
        } lg:flex lg:w-72 bg-slate-900 text-slate-200 flex-shrink-0 flex-col justify-between border-r border-slate-800`}
      >
        <div className="p-5 overflow-y-auto">
          {/* Marka Logosu */}
          <div className="flex items-center justify-between lg:justify-start gap-3 pb-6 border-b border-slate-800">
            <div className="flex items-center gap-3">
              <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-700 flex items-center justify-center text-white shadow-lg shadow-emerald-950/50">
                <Building2 className="w-6 h-6" />
              </div>
              <div>
                <h1 className="font-extrabold text-sm text-white tracking-wide leading-tight">
                  BUILD LEDGER
                </h1>
                <p className="text-[11px] text-emerald-400 font-semibold tracking-wider mt-0.5">
                  İNŞAAT YÖNETİM PANELİ
                </p>
              </div>
            </div>
            <button
              onClick={() => setMobileMenuOpen(false)}
              className="lg:hidden p-1.5 rounded-lg bg-slate-800 text-slate-300"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Aktif Şantiye Hesap Kartı */}
          <div className="mt-5 p-3.5 rounded-xl bg-slate-800/70 border border-slate-700/70">
            <div className="flex items-center gap-2 text-xs text-slate-400 mb-1">
              <Landmark className="w-3.5 h-3.5 text-emerald-400" />
              <span className="truncate">{activeSite?.account_title || 'Şantiye Hesabı'}</span>
            </div>
            <div className="text-xs font-semibold text-white truncate">
              {activeSite
                ? `${activeSite.bank_name}${activeSite.bank_branch ? ` • ${activeSite.bank_branch}` : ''}`
                : 'Şantiye seçilmedi'}
            </div>
            <div className="text-[11px] text-emerald-400 font-mono mt-1">
              {canViewBankBalance
                ? formatTL(activeSite?.summary?.net_balance ?? 0)
                : '•••••• ₺'}
            </div>
          </div>

          {/* Navigasyon */}
          <nav className="mt-6 space-y-1.5">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => {
                    setActiveTab(item.id);
                    setMobileMenuOpen(false);
                  }}
                  className={`w-full flex items-center justify-between px-3.5 py-3 rounded-xl text-sm font-medium transition-all cursor-pointer ${
                    isActive
                      ? 'bg-emerald-600 text-white shadow-lg shadow-emerald-950/40'
                      : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <Icon className={`w-5 h-5 ${isActive ? 'text-white' : 'text-slate-400'}`} />
                    <span>{item.label}</span>
                  </div>
                  {item.id === 'users' && (
                    <span className="text-[11px] px-2 py-0.5 rounded-full bg-slate-800 text-emerald-400 font-semibold">
                      {users.length}
                    </span>
                  )}
                  {item.id === 'audit' && auditLogs.length > 0 && (
                    <span className="text-[11px] px-2 py-0.5 rounded-full bg-slate-800 text-slate-300 font-semibold">
                      {auditLogs.length}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>
        </div>

        {/* Alt Kullanıcı & Oturum Kartı */}
        <div className="p-4 border-t border-slate-800 space-y-3">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-full bg-emerald-600/20 border border-emerald-500/40 flex items-center justify-center text-emerald-400 font-bold text-sm shrink-0">
              {currentUser.name.slice(0, 2).toUpperCase()}
            </div>
            <div className="overflow-hidden">
              <div className="text-xs font-semibold text-white truncate">{currentUser.name}</div>
              <div className="text-[11px] text-slate-400 truncate">{currentUser.role}</div>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <button
              onClick={() => setShowPasswordModal(true)}
              className="flex items-center justify-center gap-1.5 py-1.5 px-2.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-[11px] font-semibold cursor-pointer"
            >
              <Key className="w-3.5 h-3.5" />
              <span>Şifre</span>
            </button>
            <button
              onClick={handleLogout}
              className="flex items-center justify-center gap-1.5 py-1.5 px-2.5 rounded-lg bg-rose-500/15 hover:bg-rose-500/25 text-rose-300 text-[11px] font-semibold cursor-pointer"
            >
              <LogOut className="w-3.5 h-3.5" />
              <span>Çıkış Yap</span>
            </button>
          </div>
        </div>
      </aside>

      {/* Sağ Ana İçerik Alanı */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Üst Başlık & Aksiyon Çubuğu (Topbar) */}
        <header className="bg-white border-b border-slate-200 px-4 sm:px-8 py-4 sticky top-0 z-20 shadow-sm">
          <div className="max-w-7xl mx-auto flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            {/* Sol: Aktif Şantiye Seçici + Yeni/Düzenle */}
            <div className="flex flex-wrap items-center gap-2.5">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                <Building2 className="w-4 h-4 text-emerald-600" />
                <span>Aktif Şantiye:</span>
              </div>

              {sites.length > 0 ? (
                <select
                  value={selectedSiteId ?? ''}
                  onChange={(e) => setSelectedSiteId(Number(e.target.value))}
                  className="bg-slate-100 hover:bg-slate-200/70 text-slate-800 text-sm font-semibold rounded-xl px-3.5 py-2 border border-slate-200 focus:outline-none focus:ring-2 focus:ring-emerald-500 transition cursor-pointer max-w-full"
                >
                  {sites.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.display_label || s.name}
                    </option>
                  ))}
                </select>
              ) : (
                <span className="text-xs text-slate-400 italic">Şantiye yok</span>
              )}

              {canEdit && activeSite && (
                <button
                  onClick={() => {
                    setEditingSite(activeSite);
                    setShowSiteModal(true);
                  }}
                  title="Seçili Şantiyeyi Düzenle"
                  className="p-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 border border-slate-200 transition cursor-pointer"
                >
                  <Edit3 className="w-4 h-4" />
                </button>
              )}

              {canEdit && (
                <button
                  onClick={() => {
                    setEditingSite(null);
                    setShowSiteModal(true);
                  }}
                  className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold transition cursor-pointer"
                >
                  <Plus className="w-3.5 h-3.5" />
                  <span>Yeni Şantiye</span>
                </button>
              )}
            </div>

            {/* Sağ: Kullanıcı Rozeti & Hızlı İşlem */}
            <div className="flex items-center gap-3 self-end sm:self-auto">
              <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-full bg-slate-100 border border-slate-200 text-xs font-semibold text-slate-700">
                <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                <span>{currentUser.name}</span>
              </div>

              {canAddExpense && activeSite && (
                <button
                  onClick={() => {
                    setEditingTx(null);
                    setShowTxModal(true);
                  }}
                  className="flex items-center gap-2 bg-emerald-600 hover:bg-emerald-700 active:scale-[0.99] text-white text-sm font-semibold px-4 py-2.5 rounded-xl shadow-md shadow-emerald-600/20 transition cursor-pointer"
                >
                  <Plus className="w-4 h-4" />
                  <span>Yeni İşlem Ekle</span>
                </button>
              )}
            </div>
          </div>
        </header>

        {/* Ana Sayfa İçeriği */}
        <main className="flex-1 p-4 sm:p-8 max-w-7xl w-full mx-auto space-y-6">
          {loadingSiteData && (
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <Loader2 className="w-4 h-4 animate-spin text-emerald-600" />
              <span>Şantiye verileri yükleniyor...</span>
            </div>
          )}

          {!activeSite && activeTab !== 'users' ? (
            <div className="bg-white rounded-2xl border border-dashed border-slate-300 p-12 text-center space-y-4">
              <Building2 className="w-12 h-12 text-slate-300 mx-auto" />
              <div>
                <h3 className="text-base font-bold text-slate-900">Henüz kayıtlı şantiye yok</h3>
                <p className="text-xs text-slate-500 mt-1">
                  Başlamak için ilk şantiyenizi oluşturun.
                </p>
              </div>
              {canEdit && (
                <button
                  onClick={() => {
                    setEditingSite(null);
                    setShowSiteModal(true);
                  }}
                  className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold cursor-pointer"
                >
                  <Plus className="w-4 h-4" />
                  <span>Yeni Şantiye Oluştur</span>
                </button>
              )}
            </div>
          ) : (
            <>
              {activeTab === 'dashboard' && activeSite && (
                <DashboardTab
                  site={activeSite}
                  apartments={apartments}
                  transactions={transactions}
                  canViewBankBalance={canViewBankBalance}
                  onNavigate={setActiveTab}
                />
              )}

              {activeTab === 'projects' && activeSite && (
                <ProjectsTab
                  site={activeSite}
                  apartments={apartments}
                  canEdit={canEdit}
                  canViewPrices={canViewPrices}
                  onSelectApartment={(apt) => setSelectedApartment(apt)}
                  onOpenNewApartment={() => setShowNewAptModal(true)}
                  onEditSite={() => {
                    setEditingSite(activeSite);
                    setShowSiteModal(true);
                  }}
                  onCreateSite={() => {
                    setEditingSite(null);
                    setShowSiteModal(true);
                  }}
                />
              )}

              {activeTab === 'finance' && activeSite && (
                <FinanceTab
                  site={activeSite}
                  transactions={transactions}
                  statements={statements}
                  canAddExpense={canAddExpense}
                  canViewBankBalance={canViewBankBalance}
                  onOpenImportPdf={() => setShowPdfModal(true)}
                  onOpenNewTx={() => {
                    setEditingTx(null);
                    setShowTxModal(true);
                  }}
                  onEditTx={(tx) => {
                    setEditingTx(tx);
                    setShowTxModal(true);
                  }}
                  onDeleteTx={(tx) => setPendingDelete({ kind: 'transaction', item: tx })}
                  onDeleteStatement={(st) => {
                    setDeleteAlsoTransactions(false);
                    setPendingDelete({ kind: 'statement', item: st });
                  }}
                />
              )}

              {activeTab === 'customers' && activeSite && (
                <CustomersTab customers={customers} canViewPrices={canViewPrices} />
              )}

              {activeTab === 'audit' && activeSite && (
                <AuditLogTab site={activeSite} logs={auditLogs} />
              )}

              {activeTab === 'users' && (
                <UsersTab
                  users={users}
                  currentUser={currentUser}
                  onOpenNewUser={() => setShowNewUserModal(true)}
                  onToggleStatus={handleToggleUserStatus}
                  onDeleteUser={(u) => setPendingDelete({ kind: 'user', item: u })}
                />
              )}
            </>
          )}
        </main>
      </div>

      {/* Modallar */}
      <SiteModal
        open={showSiteModal}
        editingSite={editingSite}
        canDelete={canEdit}
        onClose={() => {
          setShowSiteModal(false);
          setEditingSite(null);
        }}
        onSave={handleSaveSite}
        onRequestDelete={(s) => setPendingDelete({ kind: 'site', item: s })}
      />

      {activeSite && (
        <>
          <ApartmentDetailModal
            apartment={selectedApartment}
            siteName={activeSite.name}
            canEdit={canEdit}
            canAddPayment={canAddExpense}
            canViewPrices={canViewPrices}
            onClose={() => setSelectedApartment(null)}
            onUpdate={handleUpdateApartment}
            onRequestDelete={(apt) => setPendingDelete({ kind: 'apartment', item: apt })}
          />

          <NewApartmentModal
            open={showNewAptModal}
            siteName={activeSite.name}
            onClose={() => setShowNewAptModal(false)}
            onCreate={handleCreateApartment}
          />

          <TransactionModal
            open={showTxModal}
            siteName={activeSite.name}
            editingTx={editingTx}
            onClose={() => {
              setShowTxModal(false);
              setEditingTx(null);
            }}
            onSave={handleSaveTransaction}
          />

          <PdfImportModal
            open={showPdfModal}
            siteId={activeSite.id}
            siteName={activeSite.name}
            onClose={() => setShowPdfModal(false)}
            onCommitted={async (res) => {
              await refreshAllForSite(activeSite.id);
              showToast(res.message);
            }}
          />
        </>
      )}

      <NewUserModal
        open={showNewUserModal}
        onClose={() => setShowNewUserModal(false)}
        onCreate={handleCreateUser}
      />

      <ChangePasswordModal
        open={showPasswordModal}
        onClose={() => setShowPasswordModal(false)}
        onSuccess={(msg) => showToast(msg)}
      />

      <ConfirmModal
        open={pendingDelete !== null}
        title={deleteModalProps.title}
        description={deleteModalProps.description}
        extraCheckboxLabel={deleteModalProps.extraCheckboxLabel}
        extraChecked={deleteAlsoTransactions}
        onExtraCheckedChange={setDeleteAlsoTransactions}
        loading={deleting}
        onCancel={() => {
          setPendingDelete(null);
          setDeleteAlsoTransactions(false);
        }}
        onConfirm={handleConfirmDelete}
      />
    </div>
  );
}

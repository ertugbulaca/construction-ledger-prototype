import React from 'react';
import { Clock, Mail, Trash2, UserPlus } from 'lucide-react';
import type { User } from '../types';
import { formatDateTimeTR } from '../utils/format';

interface UsersTabProps {
  users: User[];
  currentUser: User;
  onOpenNewUser: () => void;
  onToggleStatus: (u: User) => void;
  onDeleteUser: (u: User) => void;
}

export const UsersTab: React.FC<UsersTabProps> = ({
  users,
  currentUser,
  onOpenNewUser,
  onToggleStatus,
  onDeleteUser,
}) => {
  const canManage = currentUser.is_root_admin || currentUser.permissions.manageUsers;

  return (
    <div className="space-y-6">
      <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Kullanıcı Yönetimi & Yetkilendirme</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Tüm kullanıcı şifreleri sunucuda bcrypt ile hash'lenerek saklanır. Yeni ekip üyeleri kendi hesaplarıyla giriş yapabilir.
          </p>
        </div>

        {canManage && (
          <button
            onClick={onOpenNewUser}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold shadow-sm transition self-start sm:self-auto cursor-pointer"
          >
            <UserPlus className="w-4 h-4" />
            <span>+ Yeni Kullanıcı Aç</span>
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {users.map((u) => (
          <div
            key={u.id}
            className={`bg-white p-5 rounded-2xl border shadow-sm transition ${
              u.status === 'Aktif' ? 'border-slate-200' : 'border-slate-200 opacity-65'
            }`}
          >
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="w-11 h-11 rounded-xl bg-slate-900 text-white flex items-center justify-center font-bold text-sm shrink-0">
                  {u.name.slice(0, 2).toUpperCase()}
                </div>
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="font-bold text-sm text-slate-900">{u.name}</h3>
                    <span
                      className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                        u.status === 'Aktif'
                          ? 'bg-emerald-100 text-emerald-700'
                          : 'bg-slate-200 text-slate-600'
                      }`}
                    >
                      {u.status}
                    </span>
                    {u.is_root_admin && (
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-slate-900 text-emerald-400">
                        Ana Yönetici
                      </span>
                    )}
                  </div>
                  <div className="text-xs text-slate-500 flex items-center gap-1.5 mt-0.5">
                    <Mail className="w-3.5 h-3.5" />
                    <span>{u.email}</span>
                  </div>
                  <div className="text-[11px] font-semibold text-emerald-700 mt-1">
                    Rol: {u.role}
                  </div>
                  <div className="text-[11px] text-slate-400 flex items-center gap-1 mt-0.5">
                    <Clock className="w-3 h-3" />
                    <span>Son giriş: {formatDateTimeTR(u.last_login_at)}</span>
                  </div>
                </div>
              </div>

              {canManage && !u.is_root_admin && u.id !== currentUser.id && (
                <div className="flex items-center gap-1.5 shrink-0">
                  <button
                    onClick={() => onToggleStatus(u)}
                    className="text-xs font-semibold px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-100 text-slate-700 cursor-pointer"
                  >
                    {u.status === 'Aktif' ? 'Pasife Al' : 'Aktifleştir'}
                  </button>
                  <button
                    onClick={() => onDeleteUser(u)}
                    title="Kullanıcıyı Sil"
                    className="p-1.5 rounded-lg border border-rose-200 text-rose-600 hover:bg-rose-50 cursor-pointer"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              )}
            </div>

            <div className="mt-4 pt-3 border-t border-slate-100">
              <div className="text-[11px] font-semibold text-slate-400 mb-2">
                Tanımlı Modül Yetkileri:
              </div>
              <div className="flex flex-wrap gap-1.5">
                {u.permissions.viewBankBalance && (
                  <span className="px-2 py-1 rounded-md bg-slate-100 text-slate-700 text-[11px] font-medium">
                    ✓ Banka Bakiyesi Görme
                  </span>
                )}
                {u.permissions.viewPrices && (
                  <span className="px-2 py-1 rounded-md bg-slate-100 text-slate-700 text-[11px] font-medium">
                    ✓ Daire Fiyatları Görme
                  </span>
                )}
                {u.permissions.addExpense && (
                  <span className="px-2 py-1 rounded-md bg-slate-100 text-slate-700 text-[11px] font-medium">
                    ✓ Gider / Tahsilat Ekleme
                  </span>
                )}
                {u.permissions.editApartments && (
                  <span className="px-2 py-1 rounded-md bg-slate-100 text-slate-700 text-[11px] font-medium">
                    ✓ Daire & Şantiye Düzenleme
                  </span>
                )}
                {u.permissions.manageUsers && (
                  <span className="px-2 py-1 rounded-md bg-emerald-50 text-emerald-700 text-[11px] font-semibold">
                    ✓ Kullanıcı Yönetimi
                  </span>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

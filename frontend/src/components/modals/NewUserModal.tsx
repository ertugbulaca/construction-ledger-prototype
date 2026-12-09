import React, { useState } from 'react';
import { X, Loader2 } from 'lucide-react';
import type { Permissions } from '../../types';

interface NewUserModalProps {
  open: boolean;
  onClose: () => void;
  onCreate: (payload: {
    name: string;
    email: string;
    password: string;
    role: string;
    permissions: Permissions;
  }) => Promise<void>;
}

const DEFAULT_PERMS: Permissions = {
  viewPrices: true,
  addExpense: true,
  viewBankBalance: true,
  manageUsers: false,
  editApartments: false,
};

export const NewUserModal: React.FC<NewUserModalProps> = ({ open, onClose, onCreate }) => {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('Muhasebe & Finans');
  const [permissions, setPermissions] = useState<Permissions>(DEFAULT_PERMS);
  const [saving, setSaving] = useState(false);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !email.trim() || password.length < 6) return;
    setSaving(true);
    try {
      await onCreate({
        name: name.trim(),
        email: email.trim(),
        password,
        role,
        permissions,
      });
      setName('');
      setEmail('');
      setPassword('');
      setRole('Muhasebe & Finans');
      setPermissions(DEFAULT_PERMS);
      onClose();
    } finally {
      setSaving(false);
    }
  };

  const permItems: Array<{ key: keyof Permissions; label: string }> = [
    { key: 'viewBankBalance', label: 'Banka Bakiyesi ve Ekstreleri Görme' },
    { key: 'viewPrices', label: 'Daire Fiyatları ve Sözleşmeleri Görme' },
    { key: 'addExpense', label: 'Yeni Tahsilat / Şantiye Gideri Ekleme' },
    { key: 'editApartments', label: 'Daire ve Şantiye Durumlarını Düzenleme' },
    { key: 'manageUsers', label: 'Yeni Kullanıcı Ekleme ve Yönetme Yetkisi' },
  ];

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4 overflow-y-auto">
      <div className="bg-white rounded-2xl max-w-md w-full shadow-2xl border border-slate-200 overflow-hidden animate-fadeIn">
        <div className="bg-slate-900 text-white px-6 py-4 flex items-center justify-between">
          <h3 className="text-base font-bold">Yeni Kullanıcı Hesabı Aç</h3>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg bg-slate-800 text-slate-300 hover:text-white cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Ad Soyad *</label>
            <input
              type="text"
              required
              placeholder="Örn: Ahmet Yılmaz"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                E-Posta Adresi *
              </label>
              <input
                type="email"
                required
                placeholder="ahmet@buildledger.example"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Geçici Şifre * (En az 6 karakter)
              </label>
              <input
                type="password"
                required
                minLength={6}
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Kullanıcı Rolü
            </label>
            <select
              value={role}
              onChange={(e) => setRole(e.target.value)}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
            >
              <option value="Muhasebe & Finans">Muhasebe & Finans</option>
              <option value="Şantiye Şefi">Şantiye Şefi</option>
              <option value="Satış Temsilcisi">Satış Temsilcisi</option>
              <option value="Yönetici (Tam Yetki)">Yönetici (Tam Yetki)</option>
            </select>
          </div>

          <div className="pt-2 border-t border-slate-200 space-y-2">
            <div className="text-xs font-bold text-slate-800">Erişim İzinleri:</div>
            {permItems.map((perm) => (
              <label
                key={perm.key}
                className="flex items-center gap-2.5 text-xs text-slate-700 cursor-pointer"
              >
                <input
                  type="checkbox"
                  checked={permissions[perm.key]}
                  onChange={(e) =>
                    setPermissions({ ...permissions, [perm.key]: e.target.checked })
                  }
                  className="rounded text-emerald-600 focus:ring-emerald-500"
                />
                <span>{perm.label}</span>
              </label>
            ))}
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-xl cursor-pointer"
            >
              İptal
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-5 py-2 text-xs font-semibold bg-emerald-600 hover:bg-emerald-700 disabled:opacity-60 text-white rounded-xl flex items-center gap-1.5 cursor-pointer"
            >
              {saving && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
              <span>Kullanıcıyı Oluştur</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

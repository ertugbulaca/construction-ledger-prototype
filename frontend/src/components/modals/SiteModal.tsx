import React, { useEffect, useState } from 'react';
import { X, Trash2, Loader2 } from 'lucide-react';
import type { Site } from '../../types';
import { todayISODate } from '../../utils/format';

interface SiteModalProps {
  open: boolean;
  editingSite: Site | null;
  canDelete: boolean;
  onClose: () => void;
  onSave: (payload: Record<string, unknown>, siteId?: number) => Promise<void>;
  onRequestDelete?: (site: Site) => void;
}

export const SiteModal: React.FC<SiteModalProps> = ({
  open,
  editingSite,
  canDelete,
  onClose,
  onSave,
  onRequestDelete,
}) => {
  const [name, setName] = useState('');
  const [displayLabel, setDisplayLabel] = useState('');
  const [parcelInfo, setParcelInfo] = useState('');
  const [projectType, setProjectType] = useState('Kentsel Dönüşüm & Kat Karşılığı');
  const [location, setLocation] = useState('');
  const [startDate, setStartDate] = useState(todayISODate());
  const [managerName, setManagerName] = useState('');
  const [status, setStatus] = useState('Aktif');
  const [bankName, setBankName] = useState('Garanti BBVA');
  const [bankBranch, setBankBranch] = useState('');
  const [accountNo, setAccountNo] = useState('');
  const [iban, setIban] = useState('');
  const [accountTitle, setAccountTitle] = useState('Adi Ortaklık Ana Hesabı');
  const [notes, setNotes] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!open) return;
    if (editingSite) {
      setName(editingSite.name);
      setDisplayLabel(editingSite.display_label || editingSite.name);
      setParcelInfo(editingSite.parcel_info || '');
      setProjectType(editingSite.project_type || 'Kentsel Dönüşüm & Kat Karşılığı');
      setLocation(editingSite.location || '');
      setStartDate(editingSite.start_date || '');
      setManagerName(editingSite.manager_name || '');
      setStatus(editingSite.status || 'Aktif');
      setBankName(editingSite.bank_name || 'Garanti BBVA');
      setBankBranch(editingSite.bank_branch || '');
      setAccountNo(editingSite.account_no || '');
      setIban(editingSite.iban || '');
      setAccountTitle(editingSite.account_title || 'Şantiye Hesabı');
      setNotes(editingSite.notes || '');
    } else {
      setName('');
      setDisplayLabel('');
      setParcelInfo('');
      setProjectType('Kentsel Dönüşüm & Kat Karşılığı');
      setLocation('');
      setStartDate(todayISODate());
      setManagerName('');
      setStatus('Aktif');
      setBankName('Garanti BBVA');
      setBankBranch('');
      setAccountNo('');
      setIban('');
      setAccountTitle('Şantiye Proje Hesabı');
      setNotes('');
    }
  }, [open, editingSite]);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setSaving(true);
    try {
      await onSave(
        {
          name: name.trim(),
          display_label: (displayLabel.trim() || name.trim()),
          parcel_info: parcelInfo.trim() || null,
          project_type: projectType.trim() || 'Kentsel Dönüşüm & Kat Karşılığı',
          location: location.trim() || null,
          start_date: startDate || null,
          manager_name: managerName.trim() || null,
          status,
          bank_name: bankName.trim() || 'Garanti BBVA',
          bank_branch: bankBranch.trim() || null,
          account_no: accountNo.trim() || null,
          iban: iban.trim() || null,
          account_title: accountTitle.trim() || 'Şantiye Hesabı',
          notes: notes.trim() || null,
        },
        editingSite?.id
      );
      onClose();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4 overflow-y-auto">
      <div className="bg-white rounded-2xl max-w-2xl w-full shadow-2xl border border-slate-200 overflow-hidden my-8 animate-fadeIn">
        <div className="bg-slate-900 text-white px-6 py-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] text-emerald-400 font-semibold uppercase tracking-wider">
              Şantiye Yönetimi
            </div>
            <h3 className="text-base font-bold">
              {editingSite ? `Şantiyeyi Düzenle: ${editingSite.name}` : 'Yeni Şantiye Oluştur'}
            </h3>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg bg-slate-800 text-slate-300 hover:text-white cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4 max-h-[80vh] overflow-y-auto">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Şantiye Adı *
              </label>
              <input
                type="text"
                required
                placeholder="Örn: Kadıköy Park Evleri"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Konum / Adres
              </label>
              <input
                type="text"
                placeholder="Örn: Merkez Mah., İstanbul"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3.5">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Ada / Parsel
              </label>
              <input
                type="text"
                placeholder="Örn: Ada 101 / Parsel 12"
                value={parcelInfo}
                onChange={(e) => setParcelInfo(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Başlangıç Tarihi
              </label>
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Sorumlu Kişi / Şantiye Şefi
              </label>
              <input
                type="text"
                placeholder="Örn: Ahmet Usta"
                value={managerName}
                onChange={(e) => setManagerName(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Proje Tipi
              </label>
              <input
                type="text"
                value={projectType}
                onChange={(e) => setProjectType(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Şantiye Durumu
              </label>
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500"
              >
                <option value="Aktif">Aktif</option>
                <option value="Planlama">Planlama</option>
                <option value="Tamamlandı">Tamamlandı</option>
              </select>
            </div>
          </div>

          <div className="pt-3 border-t border-slate-200">
            <div className="text-xs font-bold text-slate-800 mb-3">
              Şantiye Banka Hesap Bilgileri (İzole Bilanço)
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Banka Adı
                </label>
                <input
                  type="text"
                  value={bankName}
                  onChange={(e) => setBankName(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Şube
                </label>
                <input
                  type="text"
                  placeholder="Örn: Merkez Şubesi"
                  value={bankBranch}
                  onChange={(e) => setBankBranch(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Hesap Numarası
                </label>
                <input
                  type="text"
                  placeholder="Örn: 100-0000001"
                  value={accountNo}
                  onChange={(e) => setAccountNo(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  IBAN
                </label>
                <input
                  type="text"
                  placeholder="TR00 0000 0000 0000 0000 0000 00"
                  value={iban}
                  onChange={(e) => setIban(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500 font-mono"
                />
              </div>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Notlar
            </label>
            <textarea
              rows={2}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Şantiye ile ilgili ek notlar..."
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500"
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 pt-3 border-t border-slate-200">
            <div>
              {editingSite && canDelete && onRequestDelete && (
                <button
                  type="button"
                  onClick={() => onRequestDelete(editingSite)}
                  className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold text-rose-600 hover:bg-rose-50 border border-rose-200 cursor-pointer"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  <span>Şantiyeyi Sil</span>
                </button>
              )}
            </div>

            <div className="flex items-center gap-2">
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
                className="px-5 py-2 text-xs font-semibold bg-emerald-600 hover:bg-emerald-700 disabled:opacity-60 text-white rounded-xl shadow-sm flex items-center gap-1.5 cursor-pointer"
              >
                {saving && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                <span>{editingSite ? 'Değişiklikleri Kaydet' : 'Şantiyeyi Oluştur'}</span>
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
};

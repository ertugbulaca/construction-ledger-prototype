import React, { useEffect, useState } from 'react';
import { X, Loader2 } from 'lucide-react';
import type { Transaction } from '../../types';
import { todayISODate } from '../../utils/format';

interface TransactionModalProps {
  open: boolean;
  siteName: string;
  editingTx: Transaction | null;
  onClose: () => void;
  onSave: (
    payload: {
      tx_date: string;
      direction: 'in' | 'out';
      amount: number;
      counterparty: string;
      category: string;
      description: string;
      apartment_no: number | null;
    },
    txId?: number
  ) => Promise<void>;
}

export const TransactionModal: React.FC<TransactionModalProps> = ({
  open,
  siteName,
  editingTx,
  onClose,
  onSave,
}) => {
  const [txDate, setTxDate] = useState(todayISODate());
  const [direction, setDirection] = useState<'in' | 'out'>('in');
  const [category, setCategory] = useState('Para Transferi');
  const [amount, setAmount] = useState('');
  const [counterparty, setCounterparty] = useState('');
  const [apartmentNo, setApartmentNo] = useState('');
  const [description, setDescription] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!open) return;
    if (editingTx) {
      setTxDate(editingTx.tx_date);
      setDirection(editingTx.direction);
      setCategory(editingTx.category);
      setAmount(String(editingTx.amount));
      setCounterparty(editingTx.counterparty);
      setApartmentNo(editingTx.apartment_no !== null ? String(editingTx.apartment_no) : '');
      setDescription(editingTx.description);
    } else {
      setTxDate(todayISODate());
      setDirection('in');
      setCategory('Para Transferi');
      setAmount('');
      setCounterparty('');
      setApartmentNo('');
      setDescription('');
    }
  }, [open, editingTx]);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const numericAmount = parseFloat(amount);
    if (!numericAmount || numericAmount <= 0) return;

    setSaving(true);
    try {
      await onSave(
        {
          tx_date: txDate,
          direction,
          amount: numericAmount,
          counterparty: counterparty.trim(),
          category: category.trim() || 'Para Transferi',
          description: description.trim() || `${counterparty.trim()} - ${category}`,
          apartment_no: apartmentNo ? parseInt(apartmentNo, 10) : null,
        },
        editingTx?.id
      );
      onClose();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4 overflow-y-auto">
      <div className="bg-white rounded-2xl max-w-md w-full shadow-2xl border border-slate-200 overflow-hidden animate-fadeIn">
        <div className="bg-slate-900 text-white px-6 py-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] text-emerald-400 font-semibold">{siteName}</div>
            <h3 className="text-base font-bold">
              {editingTx ? 'Finansal İşlemi Düzenle' : 'Yeni Finansal İşlem Ekle'}
            </h3>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg bg-slate-800 text-slate-300 hover:text-white cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div className="grid grid-cols-2 gap-2 bg-slate-100 p-1 rounded-xl">
            <button
              type="button"
              onClick={() => setDirection('in')}
              className={`py-2 rounded-lg text-xs font-bold transition cursor-pointer ${
                direction === 'in' ? 'bg-emerald-600 text-white shadow-xs' : 'text-slate-600'
              }`}
            >
              + Hesaba Giren (Tahsilat)
            </button>
            <button
              type="button"
              onClick={() => setDirection('out')}
              className={`py-2 rounded-lg text-xs font-bold transition cursor-pointer ${
                direction === 'out' ? 'bg-rose-600 text-white shadow-xs' : 'text-slate-600'
              }`}
            >
              - Hesaptan Çıkan (Gider)
            </button>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Tarih *</label>
              <input
                type="date"
                required
                value={txDate}
                onChange={(e) => setTxDate(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Tutar (₺) *
              </label>
              <input
                type="number"
                step="0.01"
                min="0.01"
                required
                placeholder="Örn: 250000"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Kategori</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
              >
                <option value="Para Transferi">Para Transferi (FAST/HVL)</option>
                <option value="Para Çekme">Para Çekme</option>
                <option value="Malzeme & Taşeron">Malzeme & Taşeron</option>
                <option value="Sigorta">Sigorta</option>
                <option value="Vergi & Harç">Vergi & Harç</option>
                <option value="Diğer">Diğer</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                İlgili Daire No (Opsiyonel)
              </label>
              <input
                type="number"
                min="1"
                placeholder="Örn: 25"
                value={apartmentNo}
                onChange={(e) => setApartmentNo(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Müşteri / Taşeron / Kurum Adı *
            </label>
            <input
              type="text"
              required
              placeholder="Örn: Ahmet Yılmaz veya Örnek Demir Çelik A.Ş."
              value={counterparty}
              onChange={(e) => setCounterparty(e.target.value)}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              İşlem Açıklaması
            </label>
            <textarea
              rows={2}
              placeholder="Banka dekont açıklaması veya gider detayı..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
            />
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
              className="px-5 py-2 text-xs font-semibold bg-emerald-600 hover:bg-emerald-700 disabled:opacity-60 text-white rounded-xl shadow-sm flex items-center gap-1.5 cursor-pointer"
            >
              {saving && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
              <span>{editingTx ? 'Güncelle' : 'İşlemi Kaydet'}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

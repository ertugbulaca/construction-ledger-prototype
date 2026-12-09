import React, { useEffect, useState } from 'react';
import { Plus, Trash2, X, Loader2 } from 'lucide-react';
import type { Apartment } from '../../types';
import { formatTL, todayISODate } from '../../utils/format';

interface ApartmentDetailModalProps {
  apartment: Apartment | null;
  siteName: string;
  canEdit: boolean;
  canAddPayment: boolean;
  canViewPrices: boolean;
  onClose: () => void;
  onUpdate: (
    aptId: number,
    payload: {
      customer_name: string;
      status: string;
      total_price: number;
      contract_note: string;
      phone?: string;
      payment_amount?: number;
      payment_note?: string;
      payment_date?: string;
    }
  ) => Promise<void>;
  onRequestDelete: (apt: Apartment) => void;
}

export const ApartmentDetailModal: React.FC<ApartmentDetailModalProps> = ({
  apartment,
  siteName,
  canEdit,
  canAddPayment,
  canViewPrices,
  onClose,
  onUpdate,
  onRequestDelete,
}) => {
  const [customerName, setCustomerName] = useState('');
  const [phone, setPhone] = useState('');
  const [statusEdit, setStatusEdit] = useState('Satılık');
  const [totalPrice, setTotalPrice] = useState('');
  const [contractNote, setContractNote] = useState('');
  const [paymentAmount, setPaymentAmount] = useState('');
  const [paymentNote, setPaymentNote] = useState('');
  const [paymentDate, setPaymentDate] = useState(todayISODate());
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!apartment) return;
    setCustomerName(apartment.customer_name === '-' ? '' : apartment.customer_name);
    setPhone(apartment.phone || '');
    setStatusEdit(apartment.status);
    setTotalPrice(String(apartment.total_price || 0));
    setContractNote(apartment.contract_note || '');
    setPaymentAmount('');
    setPaymentNote('');
    setPaymentDate(todayISODate());
  }, [apartment]);

  if (!apartment) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const added = parseFloat(paymentAmount);
      await onUpdate(apartment.id, {
        customer_name: customerName.trim() || '-',
        phone: phone.trim() || undefined,
        status: statusEdit,
        total_price: parseFloat(totalPrice) || 0,
        contract_note: contractNote.trim(),
        payment_amount: added > 0 ? added : undefined,
        payment_note: paymentNote.trim() || undefined,
        payment_date: added > 0 ? paymentDate : undefined,
      });
      setPaymentAmount('');
      setPaymentNote('');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4 overflow-y-auto">
      <div className="bg-white rounded-2xl max-w-lg w-full shadow-2xl border border-slate-200 overflow-hidden animate-fadeIn my-8">
        <div className="bg-slate-900 text-white px-6 py-4 flex items-center justify-between">
          <div>
            <div className="text-xs text-emerald-400 font-semibold">
              {siteName} • {apartment.floor}
            </div>
            <h3 className="text-lg font-bold">
              Daire {apartment.no} ({apartment.unit_type})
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
          {canViewPrices && (
            <div className="grid grid-cols-2 gap-3">
              <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200">
                <div className="text-[11px] text-emerald-800 font-semibold">Toplam Tahsil Edilen</div>
                <div className="text-base font-extrabold text-emerald-700 mt-0.5">
                  {formatTL(apartment.paid_amount)}
                </div>
              </div>
              <div className="p-3 rounded-xl bg-slate-100 border border-slate-200">
                <div className="text-[11px] text-slate-600 font-semibold">Sözleşme Bedeli</div>
                <div className="text-base font-extrabold text-slate-900 mt-0.5">
                  {apartment.total_price > 0 ? formatTL(apartment.total_price) : 'Kat Karşılığı'}
                </div>
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Daire Sahibi / Müşteri
              </label>
              <input
                type="text"
                disabled={!canEdit}
                value={customerName}
                onChange={(e) => setCustomerName(e.target.value)}
                placeholder="Ad Soyad giriniz..."
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500 disabled:bg-slate-100"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Daire Durumu
              </label>
              <select
                disabled={!canEdit}
                value={statusEdit}
                onChange={(e) => setStatusEdit(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500 disabled:bg-slate-100"
              >
                <option value="Satılık">Satılık</option>
                <option value="Peşinat Alındı">Peşinat Alındı</option>
                <option value="Taksitli">Taksitli</option>
                <option value="Rezerve">Rezerve</option>
                <option value="Hak Sahibi">Hak Sahibi (Kat Karşılığı)</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {canViewPrices && (
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Sözleşme Bedeli (₺)
                </label>
                <input
                  type="number"
                  step="0.01"
                  disabled={!canEdit}
                  value={totalPrice}
                  onChange={(e) => setTotalPrice(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500 disabled:bg-slate-100"
                />
              </div>
            )}
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Telefon (Opsiyonel)
              </label>
              <input
                type="text"
                disabled={!canEdit}
                placeholder="0 (5xx) xxx xx xx"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500 disabled:bg-slate-100"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Sözleşme / Noter Notu
            </label>
            <textarea
              rows={2}
              disabled={!canEdit}
              value={contractNote}
              onChange={(e) => setContractNote(e.target.value)}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500 disabled:bg-slate-100"
            />
          </div>

          {canAddPayment && (
            <div className="pt-3 border-t border-slate-200">
              <div className="text-xs font-bold text-slate-900 mb-2 flex items-center gap-1.5">
                <Plus className="w-4 h-4 text-emerald-600" />
                <span>Bu Daireye Yeni Ödeme / Taksit İşle (Opsiyonel)</span>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                <div>
                  <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                    Tahsilat Tutarı (₺)
                  </label>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    placeholder="Örn: 221050"
                    value={paymentAmount}
                    onChange={(e) => setPaymentAmount(e.target.value)}
                    className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                    Ödeme Tarihi
                  </label>
                  <input
                    type="date"
                    value={paymentDate}
                    onChange={(e) => setPaymentDate(e.target.value)}
                    className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-600 mb-1">
                    Ödeme Açıklaması
                  </label>
                  <input
                    type="text"
                    placeholder="Örn: 2. Taksit"
                    value={paymentNote}
                    onChange={(e) => setPaymentNote(e.target.value)}
                    className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500"
                  />
                </div>
              </div>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-2.5 pt-2 border-t border-slate-100">
            <div>
              {canEdit && (
                <button
                  type="button"
                  onClick={() => onRequestDelete(apartment)}
                  className="flex items-center gap-1.5 px-3 py-2 text-xs font-semibold text-rose-600 hover:bg-rose-50 border border-rose-200 rounded-xl cursor-pointer"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  <span>Daireyi Sil</span>
                </button>
              )}
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-xl cursor-pointer"
              >
                Kapat
              </button>
              {(canEdit || canAddPayment) && (
                <button
                  type="submit"
                  disabled={saving}
                  className="px-5 py-2 text-xs font-semibold bg-emerald-600 hover:bg-emerald-700 disabled:opacity-60 text-white rounded-xl shadow-sm flex items-center gap-1.5 cursor-pointer"
                >
                  {saving && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                  <span>Kaydet & Bakiyeyi Güncelle</span>
                </button>
              )}
            </div>
          </div>
        </form>
      </div>
    </div>
  );
};

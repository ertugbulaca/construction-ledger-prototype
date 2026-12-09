import React, { useState } from 'react';
import { X, Loader2 } from 'lucide-react';

interface NewApartmentModalProps {
  open: boolean;
  siteName: string;
  onClose: () => void;
  onCreate: (payload: {
    floor: string;
    no: number;
    unit_type: string;
    facade: string;
    status: string;
    customer_name: string;
    total_price: number;
    contract_note: string;
  }) => Promise<void>;
}

export const NewApartmentModal: React.FC<NewApartmentModalProps> = ({
  open,
  siteName,
  onClose,
  onCreate,
}) => {
  const [floor, setFloor] = useState('5. Kat');
  const [customFloor, setCustomFloor] = useState('');
  const [no, setNo] = useState('');
  const [unitType, setUnitType] = useState('2+1');
  const [facade, setFacade] = useState('Ön Cephe');
  const [status, setStatus] = useState('Satılık');
  const [customerName, setCustomerName] = useState('');
  const [totalPrice, setTotalPrice] = useState('');
  const [contractNote, setContractNote] = useState('');
  const [saving, setSaving] = useState(false);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const num = parseInt(no, 10);
    if (!num) return;
    const finalFloor = floor === '__custom__' ? customFloor.trim() || '1. Kat' : floor;
    setSaving(true);
    try {
      await onCreate({
        floor: finalFloor,
        no: num,
        unit_type: unitType.trim() || '2+1',
        facade: facade.trim() || 'Ön Cephe',
        status,
        customer_name: customerName.trim() || '-',
        total_price: parseFloat(totalPrice) || 0,
        contract_note: contractNote.trim() || 'Yeni eklenen bağımsız bölüm',
      });
      setNo('');
      setCustomerName('');
      setTotalPrice('');
      setContractNote('');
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
            <h3 className="text-base font-bold">Yeni Bağımsız Bölüm / Daire Ekle</h3>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg bg-slate-800 text-slate-300 hover:text-white cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Kat</label>
              <select
                value={floor}
                onChange={(e) => setFloor(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
              >
                <option value="10. Kat">10. Kat</option>
                <option value="9. Kat">9. Kat</option>
                <option value="8. Kat">8. Kat</option>
                <option value="7. Kat">7. Kat</option>
                <option value="6. Kat">6. Kat</option>
                <option value="5. Kat">5. Kat</option>
                <option value="4. Kat">4. Kat</option>
                <option value="3. Kat">3. Kat</option>
                <option value="2. Kat">2. Kat</option>
                <option value="1. Kat">1. Kat</option>
                <option value="Zemin Kat">Zemin Kat</option>
                <option value="Bodrum Kat">Bodrum Kat</option>
                <option value="__custom__">Diğer (Özel Kat)...</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Daire No *
              </label>
              <input
                type="number"
                required
                min="1"
                placeholder="Örn: 31"
                value={no}
                onChange={(e) => setNo(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
              />
            </div>
          </div>

          {floor === '__custom__' && (
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Özel Kat Adı
              </label>
              <input
                type="text"
                required
                placeholder="Örn: Çatı Dubleks veya 11. Kat"
                value={customFloor}
                onChange={(e) => setCustomFloor(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
              />
            </div>
          )}

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Tip</label>
              <input
                type="text"
                value={unitType}
                onChange={(e) => setUnitType(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Cephe</label>
              <input
                type="text"
                value={facade}
                onChange={(e) => setFacade(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Durum</label>
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
              >
                <option value="Satılık">Satılık</option>
                <option value="Rezerve">Rezerve</option>
                <option value="Peşinat Alındı">Peşinat Alındı</option>
                <option value="Taksitli">Taksitli</option>
                <option value="Hak Sahibi">Hak Sahibi</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Satış Fiyatı (₺)
              </label>
              <input
                type="number"
                min="0"
                step="0.01"
                placeholder="Örn: 3600000"
                value={totalPrice}
                onChange={(e) => setTotalPrice(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Müşteri / Hak Sahibi (Opsiyonel)
            </label>
            <input
              type="text"
              placeholder="Atanmadıysa boş bırakın"
              value={customerName}
              onChange={(e) => setCustomerName(e.target.value)}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Sözleşme / Not (Opsiyonel)
            </label>
            <input
              type="text"
              placeholder="Örn: Satışa hazır müteahhit payı"
              value={contractNote}
              onChange={(e) => setContractNote(e.target.value)}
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
              className="px-5 py-2 text-xs font-semibold bg-emerald-600 hover:bg-emerald-700 disabled:opacity-60 text-white rounded-xl flex items-center gap-1.5 cursor-pointer"
            >
              {saving && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
              <span>Daireyi Ekle</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

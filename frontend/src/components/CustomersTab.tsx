import React, { useMemo, useState } from 'react';
import { Phone, Search } from 'lucide-react';
import type { Customer } from '../types';
import { formatTL } from '../utils/format';

interface CustomersTabProps {
  customers: Customer[];
  canViewPrices: boolean;
}

export const CustomersTab: React.FC<CustomersTabProps> = ({ customers, canViewPrices }) => {
  const [search, setSearch] = useState('');

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return customers;
    return customers.filter(
      (c) =>
        c.name.toLowerCase().includes(q) ||
        (c.apartment_no !== null && String(c.apartment_no).includes(q))
    );
  }, [customers, search]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">
            Müşteriler & Kentsel Dönüşüm Hak Sahipleri
          </h2>
          <p className="text-xs text-slate-500">
            Sözleşme imzalayan ve banka üzerinden ödeme gerçekleştiren tüm cari kayıtlar ({filtered.length} Kişi)
          </p>
        </div>

        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Müşteri adı veya daire no ara..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-9 pr-4 py-2.5 bg-white border border-slate-200 rounded-xl text-xs w-full sm:w-72 shadow-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
          />
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="bg-white p-10 rounded-2xl border border-dashed border-slate-300 text-center text-xs text-slate-400">
          Bu şantiyede eşleşen müşteri veya hak sahibi kaydı bulunamadı.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {filtered.map((cust, idx) => (
            <div
              key={`${cust.name}-${cust.apartment_no ?? idx}`}
              className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm hover:shadow-md transition flex flex-col justify-between"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-full bg-slate-900 text-emerald-400 flex items-center justify-center font-bold text-sm shrink-0">
                      {cust.name.slice(0, 2).toUpperCase()}
                    </div>
                    <div>
                      <h4 className="font-bold text-sm text-slate-900">{cust.name}</h4>
                      <div className="flex items-center gap-2 text-xs text-slate-500 mt-0.5">
                        <Phone className="w-3 h-3" />
                        <span>{cust.phone}</span>
                      </div>
                    </div>
                  </div>

                  {cust.apartment_no !== null && (
                    <span className="px-2.5 py-1 rounded-lg bg-blue-50 text-blue-700 text-xs font-extrabold shrink-0">
                      Daire {cust.apartment_no}
                    </span>
                  )}
                </div>

                <p className="mt-3 text-xs text-slate-600 bg-slate-50 p-2.5 rounded-xl border border-slate-100 line-clamp-2">
                  {cust.note}
                </p>
              </div>

              <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between">
                <div>
                  <div className="text-[11px] text-slate-400">Toplam Tahsil Edilen</div>
                  <div className="text-sm font-extrabold text-emerald-600">
                    {canViewPrices ? formatTL(cust.total_paid) : '•••••• ₺'}
                  </div>
                </div>
                <span className="px-2.5 py-1 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-700">
                  {cust.status}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

import React from 'react';
import {
  ArrowDownRight,
  ArrowUpRight,
  ChevronRight,
  Home,
  Landmark,
  MapPin,
  UserCheck,
  Calendar,
} from 'lucide-react';
import type { Apartment, Site, TabId, Transaction } from '../types';
import { formatDateTR, formatDateTimeTR, formatTL, getStatusStyle } from '../utils/format';

interface DashboardTabProps {
  site: Site;
  apartments: Apartment[];
  transactions: Transaction[];
  canViewBankBalance: boolean;
  onNavigate: (tab: TabId) => void;
}

export const DashboardTab: React.FC<DashboardTabProps> = ({
  site,
  apartments,
  transactions,
  canViewBankBalance,
  onNavigate,
}) => {
  const summary = site.summary ?? {
    total_in: 0,
    total_out: 0,
    net_balance: 0,
    in_count: 0,
    out_count: 0,
    total_transactions: 0,
    active_contracts: 0,
    total_apartments: apartments.length,
    monthly_cashflow: [],
  };

  const maxMonthlyVal = Math.max(
    1,
    ...summary.monthly_cashflow.flatMap((m) => [m.total_in, m.total_out])
  );

  const occupancyPct = Math.round(
    (summary.active_contracts / (summary.total_apartments || 1)) * 100
  );

  const maskMoney = (v: number) => (canViewBankBalance ? formatTL(v) : '•••••• ₺');

  return (
    <div className="space-y-6">
      {/* Başlık */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
        <div>
          <h2 className="text-xl sm:text-2xl font-bold text-slate-900">
            Şantiye & Finans Genel Bakış
          </h2>
          <p className="text-sm text-slate-500">
            {site.name} güncel tahsilat, gider ve daire satış özeti
          </p>
          <div className="flex flex-wrap items-center gap-3 mt-1.5 text-xs text-slate-500">
            {site.location && (
              <span className="inline-flex items-center gap-1">
                <MapPin className="w-3.5 h-3.5 text-emerald-600" />
                {site.location}
              </span>
            )}
            {site.manager_name && (
              <span className="inline-flex items-center gap-1">
                <UserCheck className="w-3.5 h-3.5 text-emerald-600" />
                Sorumlu: {site.manager_name}
              </span>
            )}
            {site.start_date && (
              <span className="inline-flex items-center gap-1">
                <Calendar className="w-3.5 h-3.5 text-emerald-600" />
                Başlangıç: {formatDateTR(site.start_date)}
              </span>
            )}
          </div>
        </div>
        <div className="text-xs text-slate-500 bg-white px-3 py-1.5 rounded-lg border border-slate-200 self-start">
          Son Güncelleme: {formatDateTimeTR(site.updated_at)}
        </div>
      </div>

      {/* 4 KPI Özet Kartı */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm hover:shadow-md transition">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Toplam Tahsilat (Giren)
            </span>
            <div className="w-9 h-9 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
              <ArrowUpRight className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 text-2xl font-extrabold text-slate-900">
            {maskMoney(summary.total_in)}
          </div>
          <div className="mt-2 flex items-center gap-1.5 text-xs text-emerald-600 font-medium">
            <span>{summary.in_count} adet banka tahsilatı</span>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm hover:shadow-md transition">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Şantiye Gider & Çıkış
            </span>
            <div className="w-9 h-9 rounded-xl bg-rose-50 text-rose-600 flex items-center justify-center">
              <ArrowDownRight className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 text-2xl font-extrabold text-slate-900">
            {maskMoney(summary.total_out)}
          </div>
          <div className="mt-2 flex items-center gap-1.5 text-xs text-rose-600 font-medium">
            <span>{summary.out_count} adet ödeme / nakit çekim</span>
          </div>
        </div>

        <div className="bg-gradient-to-br from-slate-900 to-slate-800 p-5 rounded-2xl border border-slate-700 shadow-md text-white">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
              Net Banka Bakiyesi
            </span>
            <div className="w-9 h-9 rounded-xl bg-emerald-500/20 text-emerald-400 flex items-center justify-center">
              <Landmark className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 text-2xl font-extrabold text-emerald-400">
            {maskMoney(summary.net_balance)}
          </div>
          <div className="mt-2 flex items-center gap-1.5 text-xs text-slate-300 truncate">
            <span>
              {site.bank_name}
              {site.account_no ? ` • ${site.account_no}` : ''}
            </span>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm hover:shadow-md transition">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Aktif Sözleşme / Daire
            </span>
            <div className="w-9 h-9 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center">
              <Home className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 text-2xl font-extrabold text-slate-900">
            {summary.active_contracts} / {summary.total_apartments}
          </div>
          <div className="mt-2 flex items-center gap-1.5 text-xs text-blue-600 font-medium">
            <span>Doluluk & Sözleşme Oranı: %{occupancyPct}</span>
          </div>
        </div>
      </div>

      {/* Orta Bölüm: Dinamik Aylık Nakit Akışı & Daire Durum Dağılımı */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-6">
            <div>
              <h3 className="text-base font-bold text-slate-900">
                Dönemsel Nakit Akışı (Canlı Veritabanı)
              </h3>
              <p className="text-xs text-slate-500">
                {site.name} aylık tahsilat ve şantiye gider karşılaştırması
              </p>
            </div>
            <div className="flex items-center gap-4 text-xs font-semibold">
              <span className="flex items-center gap-1.5 text-emerald-700">
                <span className="w-3 h-3 rounded-sm bg-emerald-500"></span> Tahsilat
              </span>
              <span className="flex items-center gap-1.5 text-rose-700">
                <span className="w-3 h-3 rounded-sm bg-rose-500"></span> Şantiye Gideri
              </span>
            </div>
          </div>

          {summary.monthly_cashflow.length === 0 ? (
            <div className="py-10 text-center text-xs text-slate-400 bg-slate-50 rounded-xl border border-dashed border-slate-200">
              Bu şantiyeye henüz finansal hareket veya PDF banka ekstresi eklenmedi.
            </div>
          ) : (
            <div className="space-y-5">
              {summary.monthly_cashflow.map((m) => {
                const inPct = Math.max(m.total_in > 0 ? 4 : 0, Math.round((m.total_in / maxMonthlyVal) * 100));
                const outPct = Math.max(m.total_out > 0 ? 4 : 0, Math.round((m.total_out / maxMonthlyVal) * 100));
                return (
                  <div key={m.month_key}>
                    <div className="flex flex-wrap justify-between gap-2 text-xs font-semibold text-slate-600 mb-1.5">
                      <span>{m.month_label}</span>
                      <span className="text-slate-500">
                        Giren: {maskMoney(m.total_in)} | Çıkan: {maskMoney(m.total_out)} | Net:{' '}
                        <strong className={m.net >= 0 ? 'text-emerald-700' : 'text-rose-700'}>
                          {maskMoney(m.net)}
                        </strong>
                      </span>
                    </div>
                    <div className="space-y-1.5">
                      <div className="w-full bg-slate-100 rounded-full h-3 overflow-hidden">
                        <div
                          className="bg-emerald-500 h-3 rounded-full transition-all duration-300"
                          style={{ width: `${inPct}%` }}
                        />
                      </div>
                      <div className="w-full bg-slate-100 rounded-full h-3 overflow-hidden">
                        <div
                          className="bg-rose-500 h-3 rounded-full transition-all duration-300"
                          style={{ width: `${outPct}%` }}
                        />
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm flex flex-col justify-between">
          <div>
            <h3 className="text-base font-bold text-slate-900 mb-1">Daire Durum Dağılımı</h3>
            <p className="text-xs text-slate-500 mb-5">{site.name} bağımsız bölüm özetleri</p>

            <div className="space-y-3">
              {['Peşinat Alındı', 'Taksitli', 'Satılık', 'Rezerve', 'Hak Sahibi'].map((st) => {
                const count = apartments.filter((a) => a.status === st).length;
                const style = getStatusStyle(st);
                return (
                  <div
                    key={st}
                    className="flex items-center justify-between p-2.5 rounded-xl bg-slate-50 border border-slate-100"
                  >
                    <div className="flex items-center gap-2.5">
                      <span className={`w-2.5 h-2.5 rounded-full ${style.dot}`} />
                      <span className="text-sm font-medium text-slate-700">{st}</span>
                    </div>
                    <span className={`text-xs font-bold px-2.5 py-1 rounded-lg ${style.badge}`}>
                      {count} Daire
                    </span>
                  </div>
                );
              })}
            </div>
          </div>

          <button
            onClick={() => onNavigate('projects')}
            className="mt-5 w-full py-2.5 px-4 bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold rounded-xl flex items-center justify-center gap-2 transition cursor-pointer"
          >
            <span>Kat Planını Görüntüle</span>
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Son Hesap Hareketleri Tablosu */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-5 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h3 className="text-base font-bold text-slate-900">Son Banka & Kasa Hareketleri</h3>
            <p className="text-xs text-slate-500">
              {site.bank_name} {site.iban ? `(${site.iban})` : ''} son işlemler
            </p>
          </div>
          <button
            onClick={() => onNavigate('finance')}
            className="text-xs font-semibold text-emerald-600 hover:text-emerald-700 flex items-center gap-1 self-start sm:self-auto cursor-pointer"
          >
            <span>Tüm Hareketleri Gör ({transactions.length})</span>
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 text-slate-500 text-[11px] uppercase tracking-wider border-b border-slate-200">
                <th className="py-3 px-4 font-semibold">Tarih</th>
                <th className="py-3 px-4 font-semibold">Müşteri / İlgili</th>
                <th className="py-3 px-4 font-semibold">Açıklama</th>
                <th className="py-3 px-4 font-semibold">Kategori</th>
                <th className="py-3 px-4 font-semibold text-right">Tutar</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {transactions.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-xs text-slate-400">
                    Henüz hesap hareketi bulunmuyor.
                  </td>
                </tr>
              ) : (
                transactions.slice(0, 7).map((tx) => (
                  <tr key={tx.id} className="hover:bg-slate-50/80 transition">
                    <td className="py-3 px-4 whitespace-nowrap text-xs font-medium text-slate-600">
                      {tx.date_display}
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap font-semibold text-slate-800 text-xs">
                      {tx.counterparty}
                      {tx.apartment_no !== null && (
                        <span className="ml-2 px-1.5 py-0.5 rounded bg-blue-50 text-blue-700 text-[10px]">
                          D:{tx.apartment_no}
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-xs text-slate-600 max-w-md truncate">
                      {tx.description}
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <span className="px-2.5 py-1 rounded-full text-[11px] font-medium bg-slate-100 text-slate-700">
                        {tx.category}
                      </span>
                    </td>
                    <td
                      className={`py-3 px-4 whitespace-nowrap text-right font-bold text-xs ${
                        tx.direction === 'in' ? 'text-emerald-600' : 'text-rose-600'
                      }`}
                    >
                      {canViewBankBalance ? (
                        <>
                          {tx.direction === 'in' ? '+' : '-'}
                          {formatTL(tx.amount)}
                        </>
                      ) : (
                        '•••••• ₺'
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

import React, { useMemo, useState } from 'react';
import {
  Download,
  Edit3,
  FileText,
  Plus,
  Search,
  Trash2,
  Upload,
} from 'lucide-react';
import { api } from '../api/client';
import type { BankStatementRecord, Site, Transaction } from '../types';
import { formatBytes, formatDateTR, formatDateTimeTR, formatTL } from '../utils/format';

interface FinanceTabProps {
  site: Site;
  transactions: Transaction[];
  statements: BankStatementRecord[];
  canAddExpense: boolean;
  canViewBankBalance: boolean;
  onOpenImportPdf: () => void;
  onOpenNewTx: () => void;
  onEditTx: (tx: Transaction) => void;
  onDeleteTx: (tx: Transaction) => void;
  onDeleteStatement: (st: BankStatementRecord) => void;
}

export const FinanceTab: React.FC<FinanceTabProps> = ({
  site,
  transactions,
  statements,
  canAddExpense,
  canViewBankBalance,
  onOpenImportPdf,
  onOpenNewTx,
  onEditTx,
  onDeleteTx,
  onDeleteStatement,
}) => {
  const [filterType, setFilterType] = useState<'all' | 'in' | 'out'>('all');
  const [filterCategory, setFilterCategory] = useState('all');
  const [search, setSearch] = useState('');

  const categories = useMemo(() => {
    const base = new Set(['Para Transferi', 'Para Çekme', 'Sigorta', 'Malzeme & Taşeron']);
    transactions.forEach((t) => {
      if (t.category) base.add(t.category);
    });
    return Array.from(base);
  }, [transactions]);

  const filteredTransactions = useMemo(() => {
    const q = search.trim().toLowerCase();
    return transactions.filter((t) => {
      const matchType = filterType === 'all' || t.direction === filterType;
      const matchCat = filterCategory === 'all' || t.category === filterCategory;
      const matchQ =
        !q ||
        t.description.toLowerCase().includes(q) ||
        t.counterparty.toLowerCase().includes(q) ||
        t.category.toLowerCase().includes(q) ||
        (t.apartment_no !== null && String(t.apartment_no).includes(q));
      return matchType && matchCat && matchQ;
    });
  }, [transactions, filterType, filterCategory, search]);

  const totalIn = site.summary?.total_in ?? 0;
  const totalOut = site.summary?.total_out ?? 0;
  const netBalance = site.summary?.net_balance ?? 0;

  const maskMoney = (v: number) => (canViewBankBalance ? formatTL(v) : '•••••• ₺');

  return (
    <div className="space-y-6">
      {/* Üst Başlık & Aksiyon Butonları */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">
            Banka & Kasa Hareketleri ({site.bank_name})
          </h2>
          <p className="text-xs text-slate-500">
            {site.name}
            {site.iban ? ` • IBAN: ${site.iban}` : ''}
            {site.bank_branch ? ` • ${site.bank_branch}` : ''}
          </p>
        </div>

        {canAddExpense && (
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              onClick={onOpenImportPdf}
              className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 text-xs font-semibold shadow-sm transition cursor-pointer"
            >
              <Upload className="w-4 h-4 text-emerald-600" />
              <span>Banka Ekstresi Aktar (PDF)</span>
            </button>

            <button
              onClick={onOpenNewTx}
              className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold shadow-sm transition cursor-pointer"
            >
              <Plus className="w-4 h-4" />
              <span>Yeni Gelir / Gider Kaydı</span>
            </button>
          </div>
        )}
      </div>

      {/* 3 Özet Şerit */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-emerald-50 border border-emerald-200 p-4 rounded-2xl">
          <div className="text-xs font-semibold text-emerald-800">Toplam Hesaba Giren</div>
          <div className="text-xl font-extrabold text-emerald-700 mt-1">
            +{maskMoney(totalIn)}
          </div>
        </div>
        <div className="bg-rose-50 border border-rose-200 p-4 rounded-2xl">
          <div className="text-xs font-semibold text-rose-800">Toplam Hesaptan Çıkan</div>
          <div className="text-xl font-extrabold text-rose-700 mt-1">
            -{maskMoney(totalOut)}
          </div>
        </div>
        <div className="bg-slate-900 text-white p-4 rounded-2xl">
          <div className="text-xs font-semibold text-slate-300">Güncel Kullanılabilir Bakiye</div>
          <div className="text-xl font-extrabold text-emerald-400 mt-1">
            {maskMoney(netBalance)}
          </div>
        </div>
      </div>

      {/* Filtre & Arama Barı */}
      <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm flex flex-col md:flex-row items-stretch md:items-center justify-between gap-3">
        <div className="flex items-center gap-1.5 bg-slate-100 p-1 rounded-xl">
          <button
            onClick={() => setFilterType('all')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
              filterType === 'all'
                ? 'bg-white text-slate-900 shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Tümü ({transactions.length})
          </button>
          <button
            onClick={() => setFilterType('in')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
              filterType === 'in'
                ? 'bg-emerald-600 text-white shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Sadece Girenler ({transactions.filter((t) => t.direction === 'in').length})
          </button>
          <button
            onClick={() => setFilterType('out')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
              filterType === 'out'
                ? 'bg-rose-600 text-white shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Sadece Çıkanlar ({transactions.filter((t) => t.direction === 'out').length})
          </button>
        </div>

        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5">
          <select
            value={filterCategory}
            onChange={(e) => setFilterCategory(e.target.value)}
            className="bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs font-semibold text-slate-700 focus:outline-none focus:ring-2 focus:ring-emerald-500"
          >
            <option value="all">Tüm Kategoriler</option>
            {categories.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>

          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="İsim, daire no veya açıklama ara..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="pl-9 pr-4 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs w-full sm:w-64 focus:outline-none focus:ring-2 focus:ring-emerald-500"
            />
          </div>
        </div>
      </div>

      {/* Hareketler Tablosu */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 text-slate-500 text-[11px] uppercase tracking-wider border-b border-slate-200">
                <th className="py-3.5 px-4 font-semibold">Tarih</th>
                <th className="py-3.5 px-4 font-semibold">Müşteri / Kurum</th>
                <th className="py-3.5 px-4 font-semibold">Daire</th>
                <th className="py-3.5 px-4 font-semibold">Banka Açıklaması</th>
                <th className="py-3.5 px-4 font-semibold">Etiket</th>
                <th className="py-3.5 px-4 font-semibold text-right">Tutar</th>
                {canAddExpense && (
                  <th className="py-3.5 px-4 font-semibold text-right">İşlem</th>
                )}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {filteredTransactions.length === 0 ? (
                <tr>
                  <td colSpan={canAddExpense ? 7 : 6} className="py-10 text-center text-slate-400">
                    Filtrelere uygun finansal hareket bulunamadı.
                  </td>
                </tr>
              ) : (
                filteredTransactions.map((tx) => (
                  <tr key={tx.id} className="hover:bg-slate-50 transition">
                    <td className="py-3.5 px-4 whitespace-nowrap font-medium text-slate-600">
                      {tx.date_display}
                    </td>
                    <td className="py-3.5 px-4 whitespace-nowrap font-bold text-slate-800">
                      {tx.counterparty}
                    </td>
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      {tx.apartment_no !== null ? (
                        <span className="px-2 py-0.5 rounded-md bg-blue-50 text-blue-700 font-bold">
                          Daire {tx.apartment_no}
                        </span>
                      ) : (
                        <span className="text-slate-400">-</span>
                      )}
                    </td>
                    <td className="py-3.5 px-4 text-slate-600 max-w-md">
                      <div className="line-clamp-2">{tx.description}</div>
                    </td>
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <span className="px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 font-medium">
                        {tx.category}
                      </span>
                    </td>
                    <td
                      className={`py-3.5 px-4 whitespace-nowrap text-right font-extrabold text-sm ${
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
                    {canAddExpense && (
                      <td className="py-3.5 px-4 whitespace-nowrap text-right">
                        <div className="inline-flex items-center gap-1">
                          <button
                            onClick={() => onEditTx(tx)}
                            title="Düzenle"
                            className="p-1.5 rounded-lg text-slate-500 hover:text-emerald-700 hover:bg-emerald-50 cursor-pointer"
                          >
                            <Edit3 className="w-3.5 h-3.5" />
                          </button>
                          <button
                            onClick={() => onDeleteTx(tx)}
                            title="Sil"
                            className="p-1.5 rounded-lg text-slate-500 hover:text-rose-700 hover:bg-rose-50 cursor-pointer"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </td>
                    )}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Arşivlenen PDF Banka Ekstreleri */}
      {canViewBankBalance && (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="p-5 border-b border-slate-200 flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-slate-900">
                Arşivlenen PDF Banka Ekstreleri ({statements.length})
              </h3>
              <p className="text-xs text-slate-500">
                {site.name} şantiyesine yüklenen orijinal banka ekstreleri — dilediğiniz zaman indirebilir veya silebilirsiniz.
              </p>
            </div>
          </div>

          {statements.length === 0 ? (
            <div className="p-8 text-center text-xs text-slate-400">
              Bu şantiye için henüz arşivlenmiş PDF banka ekstresi yok. Yukarıdaki{' '}
              <strong>"Banka Ekstresi Aktar (PDF)"</strong> butonundan yükleyebilirsiniz.
            </div>
          ) : (
            <div className="divide-y divide-slate-100">
              {statements.map((st) => (
                <div
                  key={st.id}
                  className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-slate-50"
                >
                  <div className="flex items-start gap-3">
                    <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center shrink-0">
                      <FileText className="w-5 h-5" />
                    </div>
                    <div>
                      <div className="text-xs font-bold text-slate-900">{st.original_filename}</div>
                      <div className="text-[11px] text-slate-500 mt-0.5">
                        {formatBytes(st.file_size)}
                        {st.period_start && st.period_end
                          ? ` • Dönem: ${formatDateTR(st.period_start)} - ${formatDateTR(st.period_end)}`
                          : ''}
                        {' • '}Yükleyen: {st.uploaded_by_name || 'Sistem'} ({formatDateTimeTR(st.created_at)})
                      </div>
                      <div className="flex flex-wrap items-center gap-2 mt-1">
                        <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 text-[10px] font-bold">
                          {st.imported_count} kayıt bilançoya eklendi
                        </span>
                        {st.duplicate_count > 0 && (
                          <span className="px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 text-[10px] font-bold">
                            {st.duplicate_count} mükerrer atlandı
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 self-end sm:self-center">
                    <a
                      href={api.statementDownloadUrl(site.id, st.id)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold"
                    >
                      <Download className="w-3.5 h-3.5" />
                      <span>PDF İndir</span>
                    </a>
                    {canAddExpense && (
                      <button
                        onClick={() => onDeleteStatement(st)}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl border border-rose-200 text-rose-600 hover:bg-rose-50 text-xs font-semibold cursor-pointer"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                        <span>Sil</span>
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

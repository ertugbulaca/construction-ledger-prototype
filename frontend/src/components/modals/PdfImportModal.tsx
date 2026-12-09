import React, { useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  FileText,
  Loader2,
  Trash2,
  Upload,
  X,
} from 'lucide-react';
import { api, ApiError } from '../../api/client';
import type { PreviewRow, StatementCommitResult, StatementPreview } from '../../types';
import { formatBytes, formatDateTR, formatTL } from '../../utils/format';

interface EditableRow extends PreviewRow {
  selected: boolean;
}

interface PdfImportModalProps {
  open: boolean;
  siteId: number;
  siteName: string;
  onClose: () => void;
  onCommitted: (result: StatementCommitResult) => Promise<void>;
}

export const PdfImportModal: React.FC<PdfImportModalProps> = ({
  open,
  siteId,
  siteName,
  onClose,
  onCommitted,
}) => {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [committing, setCommitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [preview, setPreview] = useState<StatementPreview | null>(null);
  const [rows, setRows] = useState<EditableRow[]>([]);

  const selectedSummary = useMemo(() => {
    const picked = rows.filter((r) => r.selected && !r.is_duplicate);
    const totalIn = picked.filter((r) => r.direction === 'in').reduce((s, r) => s + r.amount, 0);
    const totalOut = picked.filter((r) => r.direction === 'out').reduce((s, r) => s + r.amount, 0);
    return { count: picked.length, totalIn, totalOut };
  }, [rows]);

  if (!open) return null;

  const resetAndClose = async () => {
    if (preview) {
      try {
        await api.deleteStatement(siteId, preview.statement_id, false);
      } catch {
        // ignore cleanup errors
      }
    }
    setPreview(null);
    setRows([]);
    setError(null);
    onClose();
  };

  const handleFileSelected = async (file: File) => {
    setError(null);
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Lütfen yalnızca .pdf uzantılı banka ekstresi seçin.');
      return;
    }

    setUploading(true);
    try {
      const data = await api.previewStatementPdf(siteId, file);
      setPreview(data);
      setRows(
        data.rows.map((r) => ({
          ...r,
          selected: !r.is_duplicate,
        }))
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'PDF yüklenirken bir hata oluştu.');
    } finally {
      setUploading(false);
    }
  };

  const updateRow = (idx: number, patch: Partial<EditableRow>) => {
    setRows((prev) => prev.map((r) => (r.row_index === idx ? { ...r, ...patch } : r)));
  };

  const removeRow = (idx: number) => {
    setRows((prev) => prev.filter((r) => r.row_index !== idx));
  };

  const toggleAllNew = (checked: boolean) => {
    setRows((prev) =>
      prev.map((r) => (r.is_duplicate ? r : { ...r, selected: checked }))
    );
  };

  const handleCommit = async () => {
    if (!preview) return;
    const toCommit = rows.filter((r) => r.selected && !r.is_duplicate);
    if (toCommit.length === 0) {
      setError('Bilançoya kaydedilecek en az bir yeni (mükerrer olmayan) satır seçmelisiniz.');
      return;
    }

    setCommitting(true);
    setError(null);
    try {
      const res = await api.commitStatement(
        siteId,
        preview.statement_id,
        toCommit.map((r) => ({
          row_index: r.row_index,
          tx_date: r.tx_date,
          counterparty: r.counterparty.trim() || 'Bilinmeyen',
          description: r.description.trim() || r.raw_description,
          raw_description: r.raw_description,
          category: r.category.trim() || 'Para Transferi',
          direction: r.direction,
          amount: Number(r.amount) || 0,
          apartment_no: r.apartment_no,
          dedup_hash: r.dedup_hash,
        }))
      );
      setPreview(null);
      setRows([]);
      await onCommitted(res);
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Bilançoya aktarım sırasında hata oluştu.');
    } finally {
      setCommitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/65 backdrop-blur-xs flex items-center justify-center p-3 sm:p-5 overflow-y-auto">
      <div
        className={`bg-white rounded-2xl w-full shadow-2xl border border-slate-200 overflow-hidden animate-fadeIn my-4 ${
          preview ? 'max-w-6xl' : 'max-w-xl'
        }`}
      >
        <div className="bg-slate-900 text-white px-6 py-4 flex items-center justify-between">
          <div>
            <div className="text-[11px] text-emerald-400 font-semibold uppercase tracking-wider">
              {siteName} • Sunucu Taraflı PDF Ayrıştırma
            </div>
            <h3 className="text-base font-bold flex flex-wrap items-center gap-2">
              <span>
                {preview
                  ? `Ekstre Önizleme & Onay (${preview.original_filename})`
                  : 'Banka Hesap Hareketleri PDF Ekstresi Yükle'}
              </span>
              {preview?.detected_bank && (
                <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/20 border border-emerald-400/40 text-emerald-300 text-[11px] font-semibold">
                  {preview.detected_bank}
                </span>
              )}
            </h3>
          </div>
          <button
            onClick={resetAndClose}
            disabled={uploading || committing}
            className="p-1.5 rounded-lg bg-slate-800 text-slate-300 hover:text-white cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-5 sm:p-6 space-y-4">
          {error && (
            <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-rose-600" />
              <span>{error}</span>
            </div>
          )}

          {!preview ? (
            <div className="space-y-4">
              <div
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragging(true);
                }}
                onDragLeave={() => setDragging(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragging(false);
                  const file = e.dataTransfer.files?.[0];
                  if (file) handleFileSelected(file);
                }}
                onClick={() => !uploading && fileInputRef.current?.click()}
                className={`border-2 border-dashed rounded-2xl p-8 text-center transition cursor-pointer ${
                  dragging
                    ? 'border-emerald-500 bg-emerald-50'
                    : 'border-emerald-300 bg-emerald-50/40 hover:bg-emerald-50/80'
                }`}
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="application/pdf,.pdf"
                  className="hidden"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) handleFileSelected(file);
                    e.target.value = '';
                  }}
                />
                {uploading ? (
                  <div className="py-4 flex flex-col items-center gap-3">
                    <Loader2 className="w-10 h-10 text-emerald-600 animate-spin" />
                    <div className="text-sm font-bold text-slate-800">
                      PDF sunucuda ayrıştırılıyor ve mükerrer kayıtlar kontrol ediliyor...
                    </div>
                  </div>
                ) : (
                  <>
                    <Upload className="w-11 h-11 text-emerald-600 mx-auto mb-3" />
                    <div className="text-sm font-bold text-slate-800">
                      Banka Hesap Hareketleri PDF Dosyasını Sürükleyin veya Seçin
                    </div>
                    <p className="text-xs text-slate-500 mt-1.5 max-w-lg mx-auto leading-relaxed">
                      <strong>Garanti BBVA, Ziraat, İş Bankası, Yapı Kredi, Akbank, VakıfBank, Halkbank, QNB/Enpara, TEB, DenizBank, Kuveyt Türk</strong> ve diğer Türk bankalarının PDF ekstrelerini başlık yapısına göre otomatik ayrıştırır. Veriler onayınız olmadan bilançoya yazılmaz.
                    </p>
                    <button
                      type="button"
                      className="mt-4 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold shadow-sm"
                    >
                      PDF Dosyası Seç
                    </button>
                  </>
                )}
              </div>

              <div className="bg-slate-50 p-4 rounded-xl border border-slate-200 text-xs text-slate-600 space-y-1">
                <div className="font-bold text-slate-800">Güvenli Aktarım Özellikleri:</div>
                <div>• Aynı tarih + tutar + açıklamaya sahip mükerrer kayıtlar otomatik tespit edilip engellenir.</div>
                <div>• Önizleme tablosunda kişi adı, kategori, daire no ve açıklamayı dilediğiniz gibi düzenleyebilirsiniz.</div>
                <div>• Orijinal PDF dosyası şantiye arşivinde kalıcı olarak saklanır ve istenildiğinde indirilebilir.</div>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              {/* Summary banner */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
                  <div className="text-[11px] text-slate-500 font-semibold">Ayrıştırılan Satır</div>
                  <div className="text-lg font-extrabold text-slate-900 mt-0.5">
                    {preview.parsed_count} kayıt
                  </div>
                  <div className="text-[10px] text-slate-400">
                    {formatBytes(preview.file_size)}
                    {preview.period_start && preview.period_end
                      ? ` • ${formatDateTR(preview.period_start)} - ${formatDateTR(preview.period_end)}`
                      : ''}
                  </div>
                </div>
                <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200">
                  <div className="text-[11px] text-emerald-800 font-semibold">Yeni (Eklenecek)</div>
                  <div className="text-lg font-extrabold text-emerald-700 mt-0.5">
                    {selectedSummary.count} / {preview.new_count}
                  </div>
                  <div className="text-[10px] text-emerald-700">
                    Seçili Giren: +{formatTL(selectedSummary.totalIn)}
                  </div>
                </div>
                <div
                  className={`p-3 rounded-xl border ${
                    preview.duplicate_count > 0
                      ? 'bg-amber-50 border-amber-300'
                      : 'bg-slate-50 border-slate-200'
                  }`}
                >
                  <div className="text-[11px] text-amber-800 font-semibold">Mükerrer Tespit</div>
                  <div className="text-lg font-extrabold text-amber-700 mt-0.5">
                    {preview.duplicate_count} kayıt
                  </div>
                  <div className="text-[10px] text-amber-700">Çift yazım otomatik engellendi</div>
                </div>
                <div className="p-3 rounded-xl bg-rose-50 border border-rose-200">
                  <div className="text-[11px] text-rose-800 font-semibold">Seçili Çıkan (Gider)</div>
                  <div className="text-lg font-extrabold text-rose-700 mt-0.5">
                    -{formatTL(selectedSummary.totalOut)}
                  </div>
                  <div className="text-[10px] text-slate-500">
                    Net Etki: {formatTL(selectedSummary.totalIn - selectedSummary.totalOut)}
                  </div>
                </div>
              </div>

              {preview.duplicate_count > 0 && (
                <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-300 text-amber-900 text-xs flex items-start gap-2.5">
                  <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-600" />
                  <div>
                    <span className="font-bold">Mükerrer Kayıt Uyarısı:</span> Bu PDF içindeki{' '}
                    <strong>{preview.duplicate_count}</strong> işlem aynı tarih, tutar ve açıklama ile{' '}
                    <strong>{siteName}</strong> şantiyesinde zaten kayıtlı. Bilançoya çift yazılmaması için bu satırlar kilitlendi ve hariç tutuldu.
                  </div>
                </div>
              )}

              {/* Editable Table */}
              <div className="border border-slate-200 rounded-xl overflow-hidden">
                <div className="max-h-[48vh] overflow-auto">
                  <table className="w-full text-left border-collapse text-xs">
                    <thead className="sticky top-0 z-10 bg-slate-100 text-slate-600 text-[11px] uppercase tracking-wider border-b border-slate-200">
                      <tr>
                        <th className="py-2.5 px-3 w-9">
                          <input
                            type="checkbox"
                            checked={
                              rows.some((r) => !r.is_duplicate) &&
                              rows.filter((r) => !r.is_duplicate).every((r) => r.selected)
                            }
                            onChange={(e) => toggleAllNew(e.target.checked)}
                            title="Tüm yeni kayıtları seç/kaldır"
                          />
                        </th>
                        <th className="py-2.5 px-2.5">Tarih</th>
                        <th className="py-2.5 px-2.5 min-w-[180px]">Kişi / Kurum Adı</th>
                        <th className="py-2.5 px-2.5 min-w-[130px]">Etiket</th>
                        <th className="py-2.5 px-2.5 w-20">Daire</th>
                        <th className="py-2.5 px-2.5 min-w-[230px]">Açıklama</th>
                        <th className="py-2.5 px-2.5 w-24">Yön</th>
                        <th className="py-2.5 px-2.5 text-right w-32">Tutar (₺)</th>
                        <th className="py-2.5 px-2 w-10"></th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {rows.map((row) => (
                        <tr
                          key={row.row_index}
                          className={
                            row.is_duplicate
                              ? 'bg-amber-50/70 opacity-75'
                              : row.selected
                                ? 'bg-white hover:bg-slate-50'
                                : 'bg-slate-50/70 opacity-60'
                          }
                        >
                          <td className="py-2 px-3 align-top">
                            <input
                              type="checkbox"
                              disabled={row.is_duplicate}
                              checked={row.selected && !row.is_duplicate}
                              onChange={(e) => updateRow(row.row_index, { selected: e.target.checked })}
                            />
                          </td>
                          <td className="py-2 px-2.5 whitespace-nowrap align-top">
                            <input
                              type="date"
                              disabled={row.is_duplicate}
                              value={row.tx_date}
                              onChange={(e) => updateRow(row.row_index, { tx_date: e.target.value })}
                              className="px-2 py-1 border border-slate-200 rounded-lg text-[11px] bg-white disabled:bg-slate-100"
                            />
                            {row.is_duplicate && (
                              <div className="mt-1 inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-amber-200 text-amber-900 text-[10px] font-bold">
                                Mükerrer
                              </div>
                            )}
                          </td>
                          <td className="py-2 px-2.5 align-top">
                            <input
                              type="text"
                              disabled={row.is_duplicate}
                              value={row.counterparty}
                              onChange={(e) => updateRow(row.row_index, { counterparty: e.target.value })}
                              className="w-full px-2 py-1 border border-slate-200 rounded-lg text-xs font-semibold text-slate-800 bg-white disabled:bg-slate-100"
                            />
                          </td>
                          <td className="py-2 px-2.5 align-top">
                            <input
                              type="text"
                              disabled={row.is_duplicate}
                              value={row.category}
                              onChange={(e) => updateRow(row.row_index, { category: e.target.value })}
                              className="w-full px-2 py-1 border border-slate-200 rounded-lg text-[11px] bg-white disabled:bg-slate-100"
                            />
                          </td>
                          <td className="py-2 px-2.5 align-top">
                            <input
                              type="number"
                              min="1"
                              placeholder="-"
                              disabled={row.is_duplicate}
                              value={row.apartment_no ?? ''}
                              onChange={(e) =>
                                updateRow(row.row_index, {
                                  apartment_no: e.target.value ? parseInt(e.target.value, 10) : null,
                                })
                              }
                              className="w-16 px-2 py-1 border border-slate-200 rounded-lg text-xs text-center bg-white disabled:bg-slate-100"
                            />
                          </td>
                          <td className="py-2 px-2.5 align-top">
                            <input
                              type="text"
                              disabled={row.is_duplicate}
                              value={row.description}
                              onChange={(e) => updateRow(row.row_index, { description: e.target.value })}
                              className="w-full px-2 py-1 border border-slate-200 rounded-lg text-[11px] text-slate-600 bg-white disabled:bg-slate-100"
                            />
                          </td>
                          <td className="py-2 px-2.5 align-top">
                            <select
                              disabled={row.is_duplicate}
                              value={row.direction}
                              onChange={(e) =>
                                updateRow(row.row_index, { direction: e.target.value as 'in' | 'out' })
                              }
                              className={`px-2 py-1 border rounded-lg text-[11px] font-bold ${
                                row.direction === 'in'
                                  ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                                  : 'border-rose-200 bg-rose-50 text-rose-700'
                              }`}
                            >
                              <option value="in">+ Gelir</option>
                              <option value="out">- Gider</option>
                            </select>
                          </td>
                          <td className="py-2 px-2.5 text-right align-top">
                            <input
                              type="number"
                              step="0.01"
                              min="0.01"
                              disabled={row.is_duplicate}
                              value={row.amount}
                              onChange={(e) =>
                                updateRow(row.row_index, { amount: parseFloat(e.target.value) || 0 })
                              }
                              className={`w-28 px-2 py-1 border border-slate-200 rounded-lg text-xs font-extrabold text-right bg-white disabled:bg-slate-100 ${
                                row.direction === 'in' ? 'text-emerald-700' : 'text-rose-700'
                              }`}
                            />
                          </td>
                          <td className="py-2 px-2 align-top text-center">
                            <button
                              type="button"
                              onClick={() => removeRow(row.row_index)}
                              title="Satırı listeden çıkar"
                              className="p-1 text-slate-400 hover:text-rose-600 rounded cursor-pointer"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-2 border-t border-slate-200">
                <div className="flex items-center gap-2 text-xs text-slate-500">
                  <FileText className="w-4 h-4 text-emerald-600" />
                  <span>
                    Orijinal PDF dosyası onay sonrası <strong>{siteName}</strong> arşivine kaydedilir.
                  </span>
                </div>

                <div className="flex items-center gap-2 justify-end">
                  <button
                    type="button"
                    onClick={resetAndClose}
                    disabled={committing}
                    className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-xl cursor-pointer"
                  >
                    Vazgeç
                  </button>
                  <button
                    type="button"
                    onClick={handleCommit}
                    disabled={committing || selectedSummary.count === 0}
                    className="px-5 py-2.5 text-xs font-bold bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white rounded-xl shadow-sm flex items-center gap-2 cursor-pointer"
                  >
                    {committing ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <CheckCircle2 className="w-4 h-4" />
                    )}
                    <span>Bilançoya Kaydet ({selectedSummary.count} Kayıt)</span>
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

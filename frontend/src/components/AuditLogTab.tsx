import React from 'react';
import { Clock, History } from 'lucide-react';
import type { AuditLogItem, Site } from '../types';
import { formatDateTimeTR } from '../utils/format';

interface AuditLogTabProps {
  site: Site;
  logs: AuditLogItem[];
}

const ACTION_BADGES: Record<string, string> = {
  'site.create': 'bg-emerald-100 text-emerald-800',
  'site.update': 'bg-blue-100 text-blue-800',
  'apartment.create': 'bg-emerald-100 text-emerald-800',
  'apartment.update': 'bg-blue-100 text-blue-800',
  'apartment.delete': 'bg-rose-100 text-rose-800',
  'transaction.create': 'bg-emerald-100 text-emerald-800',
  'transaction.update': 'bg-blue-100 text-blue-800',
  'transaction.delete': 'bg-rose-100 text-rose-800',
  'statement.import': 'bg-indigo-100 text-indigo-800',
  'statement.delete': 'bg-rose-100 text-rose-800',
  'system.seed': 'bg-slate-200 text-slate-700',
};

export const AuditLogTab: React.FC<AuditLogTabProps> = ({ site, logs }) => {
  return (
    <div className="space-y-6">
      <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
        <div className="flex items-center gap-2.5">
          <History className="w-5 h-5 text-emerald-600" />
          <h2 className="text-xl font-bold text-slate-900">
            Şantiye Değişiklik Geçmişi ({logs.length})
          </h2>
        </div>
        <p className="text-xs text-slate-500 mt-1">
          <strong>{site.name}</strong> şantiyesinde yapılan tüm ekleme, güncelleme, silme ve PDF aktarım işlemleri izole olarak kayıt altındadır.
        </p>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        {logs.length === 0 ? (
          <div className="p-10 text-center text-xs text-slate-400">
            Bu şantiye için henüz işlem geçmişi kaydı bulunmuyor.
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {logs.map((lg) => (
              <div
                key={lg.id}
                className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-2 hover:bg-slate-50"
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`px-2 py-0.5 rounded-md text-[10px] font-bold ${
                        ACTION_BADGES[lg.action] || 'bg-slate-100 text-slate-700'
                      }`}
                    >
                      {lg.action}
                    </span>
                    <span className="text-xs font-bold text-slate-900">{lg.summary}</span>
                  </div>
                  <div className="text-[11px] text-slate-500">İşlemi yapan: {lg.user_name}</div>
                </div>
                <div className="flex items-center gap-1.5 text-[11px] text-slate-400 whitespace-nowrap">
                  <Clock className="w-3.5 h-3.5" />
                  <span>{formatDateTimeTR(lg.created_at)}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

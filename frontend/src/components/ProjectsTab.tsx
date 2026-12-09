import React, { useMemo, useState } from 'react';
import { Building2, Calendar, Edit3, MapPin, Plus, UserCheck } from 'lucide-react';
import type { Apartment, Site } from '../types';
import { formatDateTR, formatTL, getStatusStyle } from '../utils/format';

interface ProjectsTabProps {
  site: Site;
  apartments: Apartment[];
  canEdit: boolean;
  canViewPrices: boolean;
  onSelectApartment: (apt: Apartment) => void;
  onOpenNewApartment: () => void;
  onEditSite: () => void;
  onCreateSite: () => void;
}

const KNOWN_FLOOR_ORDER = [
  '10. Kat',
  '9. Kat',
  '8. Kat',
  '7. Kat',
  '6. Kat',
  '5. Kat',
  '4. Kat',
  '3. Kat',
  '2. Kat',
  '1. Kat',
  'Zemin Kat',
  'Bodrum Kat',
];

export const ProjectsTab: React.FC<ProjectsTabProps> = ({
  site,
  apartments,
  canEdit,
  canViewPrices,
  onSelectApartment,
  onOpenNewApartment,
  onEditSite,
  onCreateSite,
}) => {
  const [statusFilter, setStatusFilter] = useState('Tümü');

  const groupedApartments = useMemo(() => {
    const filtered = apartments.filter(
      (a) => statusFilter === 'Tümü' || a.status === statusFilter
    );
    const allFloors = Array.from(new Set(filtered.map((a) => a.floor)));
    allFloors.sort((a, b) => {
      const ia = KNOWN_FLOOR_ORDER.indexOf(a);
      const ib = KNOWN_FLOOR_ORDER.indexOf(b);
      if (ia !== -1 && ib !== -1) return ia - ib;
      if (ia !== -1) return -1;
      if (ib !== -1) return 1;
      return b.localeCompare(a, 'tr');
    });

    const groups: Record<string, Apartment[]> = {};
    allFloors.forEach((f) => {
      groups[f] = filtered.filter((a) => a.floor === f).sort((a, b) => b.no - a.no);
    });
    return groups;
  }, [apartments, statusFilter]);

  return (
    <div className="space-y-6">
      {/* Şantiye Bilgileri & Filtreler */}
      <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="px-2.5 py-0.5 rounded-md bg-emerald-100 text-emerald-800 text-xs font-bold">
                {site.project_type}
              </span>
              {site.parcel_info && (
                <span className="text-xs text-slate-500 font-medium">
                  Ada/Parsel: {site.parcel_info}
                </span>
              )}
              <span className="px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 text-[11px] font-semibold">
                {site.status}
              </span>
            </div>
            <h2 className="text-xl font-bold text-slate-900 mt-1">{site.name}</h2>
            <div className="flex flex-wrap items-center gap-4 mt-1 text-xs text-slate-500">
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

          {canEdit && (
            <div className="flex flex-wrap items-center gap-2">
              <button
                onClick={onEditSite}
                className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 text-xs font-semibold cursor-pointer"
              >
                <Edit3 className="w-3.5 h-3.5" />
                <span>Şantiyeyi Düzenle</span>
              </button>
              <button
                onClick={onCreateSite}
                className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold cursor-pointer"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Yeni Şantiye</span>
              </button>
              <button
                onClick={onOpenNewApartment}
                className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold shadow-sm cursor-pointer"
              >
                <Plus className="w-4 h-4" />
                <span>Yeni Daire Ekle</span>
              </button>
            </div>
          )}
        </div>

        {/* Durum Filtreleri */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-slate-100">
          <p className="text-xs text-slate-500">
            Detayları görmek, sözleşme düzenlemek, daire silmek veya yeni tahsilat eklemek için bir daire kartına tıklayın.
          </p>
          <div className="flex flex-wrap items-center gap-2">
            {['Tümü', 'Peşinat Alındı', 'Taksitli', 'Satılık', 'Rezerve', 'Hak Sahibi'].map((st) => (
              <button
                key={st}
                onClick={() => setStatusFilter(st)}
                className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition cursor-pointer ${
                  statusFilter === st
                    ? 'bg-slate-900 text-white'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                }`}
              >
                {st}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Kat Planı Grid Görünümü */}
      {Object.keys(groupedApartments).length === 0 ? (
        <div className="bg-white rounded-2xl border border-dashed border-slate-300 p-12 text-center space-y-3">
          <Building2 className="w-10 h-10 text-slate-300 mx-auto" />
          <div className="text-sm font-bold text-slate-700">
            {apartments.length === 0
              ? 'Bu şantiyede henüz kayıtlı bağımsız bölüm / daire yok.'
              : 'Seçili durum filtresine uygun daire bulunamadı.'}
          </div>
          {canEdit && apartments.length === 0 && (
            <button
              onClick={onOpenNewApartment}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold cursor-pointer"
            >
              <Plus className="w-4 h-4" />
              <span>İlk Daireyi Ekle</span>
            </button>
          )}
        </div>
      ) : (
        <div className="space-y-6">
          {Object.entries(groupedApartments).map(([floorName, floorApts]) => (
            <div
              key={floorName}
              className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden"
            >
              <div className="bg-slate-900 text-white px-5 py-3 flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  <Building2 className="w-4 h-4 text-emerald-400" />
                  <span className="font-bold text-sm tracking-wide">{floorName}</span>
                </div>
                <span className="text-xs text-slate-300">{floorApts.length} Bağımsız Bölüm</span>
              </div>

              <div className="p-5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
                {floorApts.map((apt) => {
                  const style = getStatusStyle(apt.status);
                  const progress =
                    apt.total_price > 0
                      ? Math.min(100, Math.round((apt.paid_amount / apt.total_price) * 100))
                      : 0;

                  return (
                    <div
                      key={apt.id}
                      onClick={() => onSelectApartment(apt)}
                      className={`p-4 rounded-xl border-2 transition-all cursor-pointer flex flex-col justify-between shadow-sm hover:shadow-md ${style.bg}`}
                    >
                      <div>
                        <div className="flex items-center justify-between gap-2 mb-2.5">
                          <span className="text-base font-extrabold text-slate-900">
                            Daire {apt.no}
                          </span>
                          <span
                            className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${style.badge}`}
                          >
                            {apt.status}
                          </span>
                        </div>

                        <div className="text-xs text-slate-500 font-medium mb-2">
                          {apt.unit_type} • {apt.facade}
                        </div>

                        <div className="text-xs font-bold text-slate-800 line-clamp-2 min-h-[2rem]">
                          {apt.customer_name !== '-' ? apt.customer_name : 'Müşteri Atanmadı'}
                        </div>
                      </div>

                      <div className="mt-3 pt-3 border-t border-slate-200/70">
                        {apt.status === 'Hak Sahibi' ? (
                          <div className="text-[11px] font-semibold text-slate-500">
                            Kat Karşılığı Mülk Sahibi
                          </div>
                        ) : !canViewPrices ? (
                          <div className="text-[11px] text-slate-400">Fiyat bilgisi gizli</div>
                        ) : (
                          <>
                            <div className="flex justify-between text-[11px] mb-1">
                              <span className="text-slate-500">Ödenen:</span>
                              <span className="font-bold text-emerald-700">
                                {formatTL(apt.paid_amount)}
                              </span>
                            </div>
                            {apt.total_price > 0 && (
                              <>
                                <div className="w-full bg-slate-200/80 h-1.5 rounded-full overflow-hidden">
                                  <div
                                    className="bg-emerald-600 h-1.5 rounded-full"
                                    style={{ width: `${progress}%` }}
                                  />
                                </div>
                                <div className="flex justify-between text-[10px] text-slate-500 mt-1">
                                  <span>Sözleşme: {formatTL(apt.total_price)}</span>
                                  <span>%{progress}</span>
                                </div>
                              </>
                            )}
                          </>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

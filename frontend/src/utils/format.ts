export const formatTL = (amount: number): string => {
  return (
    new Intl.NumberFormat('tr-TR', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(amount || 0) + ' ₺'
  );
};

export const formatDateTimeTR = (iso: string | null | undefined): string => {
  if (!iso) return 'Henüz giriş yapmadı';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return new Intl.DateTimeFormat('tr-TR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(d);
};

export const formatDateTR = (iso: string | null | undefined): string => {
  if (!iso) return '-';
  if (/^\d{2}\.\d{2}\.\d{4}$/.test(iso)) return iso;
  const parts = iso.split('T')[0].split('-');
  if (parts.length === 3) {
    return `${parts[2]}.${parts[1]}.${parts[0]}`;
  }
  return iso;
};

export const formatBytes = (bytes: number): string => {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
};

export const todayISODate = (): string => {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
};

export const getStatusStyle = (status: string) => {
  switch (status) {
    case 'Satılık':
      return {
        bg: 'bg-emerald-50 border-emerald-200 hover:border-emerald-400',
        badge: 'bg-emerald-100 text-emerald-800',
        dot: 'bg-emerald-500',
      };
    case 'Peşinat Alındı':
      return {
        bg: 'bg-blue-50 border-blue-200 hover:border-blue-400',
        badge: 'bg-blue-100 text-blue-800',
        dot: 'bg-blue-600',
      };
    case 'Taksitli':
      return {
        bg: 'bg-indigo-50 border-indigo-200 hover:border-indigo-400',
        badge: 'bg-indigo-100 text-indigo-800',
        dot: 'bg-indigo-600',
      };
    case 'Rezerve':
      return {
        bg: 'bg-amber-50 border-amber-200 hover:border-amber-400',
        badge: 'bg-amber-100 text-amber-800',
        dot: 'bg-amber-500',
      };
    case 'Hak Sahibi':
      return {
        bg: 'bg-slate-100 border-slate-300 hover:border-slate-400',
        badge: 'bg-slate-200 text-slate-700',
        dot: 'bg-slate-500',
      };
    default:
      return {
        bg: 'bg-white border-slate-200',
        badge: 'bg-slate-100 text-slate-800',
        dot: 'bg-slate-500',
      };
  }
};

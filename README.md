# Build Ledger — İnşaat & Şantiye Finans Yönetim Paneli

**Build Ledger**, inşaat projeleri ve çoklu şantiye operasyonları için geliştirilmiş; gerçek veritabanı, sunucu taraflı kimlik doğrulama ve otomatik PDF banka ekstresi ayrıştırma özelliklerine sahip tam teşekküllü bir finans ve proje yönetim panelidir.

---

## Öne Çıkan Özellikler

### 1. Finansal Genel Bakış & Bilanço
* **Canlı KPI Kartları:** Toplam Tahsilat, Şantiye Gider & Çıkışları, Net Banka Bakiyesi ve Aktif Sözleşme/Daire sayısı anlık olarak hesaplanır.
* **Nakit Akışı & Raporlama:** Şantiye verilerinden dinamik olarak üretilen aylık nakit akışı grafiği, 5 durumlu daire dağılımı ve son hareketler tablosu.
* **Tahsilat & Gider Takibi:** İşlem yönü (Giren/Çıkan), kategori ve metin bazlı gelişmiş filtreleme. Daire bağlantılı bir tahsilat güncellendiğinde veya silindiğinde ilgili dairenin ödenen tutarı otomatik olarak yeniden hesaplanır.

### 2. Akıllı PDF Banka Ekstresi Okuma & Arşivleme
* **Sunucu Taraflı Ayrıştırma:** Yüklenen PDF banka hesap dökümleri backend tarafında `pdfplumber` ile okunur; tarih (`GG.AA.YYYY` → ISO), kişi/kurum adı, işlem etiketi, gelir/gider yönü (`+/-`) ve Türk para birimi formatı (`221.050,00 TL` → `Decimal`) otomatik olarak ayrıştırılır.
* **Onaylı Önizleme Ekranı:** Ayrıştırılan kayıtlar doğrudan bilançoya yazılmaz; kullanıcı önce düzenlenebilir bir önizleme tablosunda kayıtları kontrol edip onayladıktan sonra aktarır.
* **Mükerrer Kayıt Koruması:** Aynı tarih, yön, tutar ve açıklamaya sahip işlemler **SHA-256** parmak izi ile tespit edilerek çift kayıt oluşumu engellenir.
* **Belge Arşivi:** Orijinal PDF ekstreleri ilgili şantiye altında güvenle saklanır, istenildiğinde indirilebilir veya bağlı işlemleriyle birlikte silinebilir.

### 3. Çoklu Şantiye, Daire & Cari Yönetimi
* **Şantiye İzolasyonu:** Sınırsız sayıda şantiye oluşturulabilir; her şantiyenin finansal verileri, daire planları, PDF arşivi ve işlem geçmişi birbirinden bağımsız tutulur.
* **İnteraktif Kat Planı:** Kat bazlı görsel daire takibi, durum filtreleri (*Peşinat Alındı, Taksitli, Satılık, Rezerve, Hak Sahibi*) ve tek ekrandan sözleşme/tahsilat yönetimi.
* **Müşteriler & Değişiklik Geçmişi (Audit Log):** Hak sahipleri ve müşterilere ait cari kartlar; her ekleme, düzenleme, silme ve PDF aktarımını kayıt altına alan şantiye bazlı denetim günlüğü.

### 4. Sunucu Taraflı Güvenlik & Rol Bazlı Yetkilendirme (RBAC)
* **Güvenli Oturum Yönetimi:** Parolalar `bcrypt` ile hash'lenerek saklanır. Başarılı giriş sonrası `HttpOnly` ve `SameSite=Lax` korumalı imzalı JWT cookie (`bl_session`) atanır.
* **API Koruması:** Geçerli oturumu olmayan tüm `/api/*` istekleri sunucu tarafından `401 Unauthorized` ile reddedilir.
* **Modül Yetkileri:** 5 ayrı yetki katmanı (`viewBankBalance`, `viewPrices`, `addExpense`, `editApartments`, `manageUsers`) hem backend hem de arayüz seviyesinde denetlenir.

---

## Teknoloji Yığını

| Katman | Teknolojiler |
| :--- | :--- |
| **Backend** | Python 3, FastAPI, SQLAlchemy 2.0, SQLite, `pdfplumber`, `bcrypt`, JWT |
| **Frontend** | React, TypeScript, Vite |
| **Test** | `pytest` (E2E API, RBAC, PDF ayrıştırıcı ve mükerrer kayıt testleri) |

---

## Gereksinimler

* **Python 3.10+**
* **Node.js 18+** ve **npm** (ilk kurulumda arayüz derlemesi için)

---

## Kurulum ve Başlatma

### 1. Ortam Değişkenlerini Ayarlayın
Örnek yapılandırma dosyasını kopyalayın:

```bash
cp .env.example .env

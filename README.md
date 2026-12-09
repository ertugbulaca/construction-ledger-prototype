# Build Ledger — İnşaat & Şantiye Finans Yönetim Paneli

**Build Ledger**, inşaat projeleri ve çoklu şantiye operasyonları için geliştirilmiş; gerçek veritabanı, sunucu taraflı kimlik doğrulama ve otomatik PDF banka ekstresi ayrıştırma özelliklerine sahip tam teşekküllü bir finans ve proje yönetim panelidir.

---

## Öne Çıkan Özellikler

### 1. Finansal Genel Bakış & Bilanço
* **Canlı KPI Kartları:** Toplam Tahsilat, Şantiye Gider & Çıkışları, Net Banka Bakiyesi ve Aktif Sözleşme/Daire sayısı anlık olarak hesaplanır.
* **Nakit Akışı & Raporlama:** Şantiye verilerinden dinamik olarak üretilen aylık nakit akışı grafiği, 5 durumlu daire dağılımı ve son hareketler tablosu.
* **Tahsilat & Gider Takibi:** İşlem yönü (Giren/Çıkan), kategori ve metin bazlı gelişmiş filtreleme. Daire bağlantılı bir tahsilat güncellendiğinde veya silindiğinde ilgili dairenin ödenen tutarı otomatik olarak yeniden hesaplanır.

### 2. Akıllı PDF Banka Ekstresi Okuma & Arşivleme
* **Çoklu Banka Desteği:** Garanti BBVA, Ziraat, İş Bankası, Yapı Kredi, Akbank, VakıfBank, Halkbank, QNB/Enpara, TEB, DenizBank, Kuveyt Türk ve diğer Türk bankaları IBAN kodu ve ekstre metinlerinden tanınır; algılanan banka önizlemede gösterilir.
* **Esnek Ekstre Ayrıştırma:** Başlık adları ve sütun sırası otomatik belirlenir; tarih/saat, valör, tek tutar veya borç/alacak sütunları, bakiye farkından yön çıkarımı ve açıklama metinleri desteklenir. Çizgili, yatay çizgili ve çizgisiz tablolar için birden fazla okuma yöntemi vardır. Taranmış, metin katmanı olmayan PDF'ler desteklenmez.
* **Kişi/Kurum Ayıklama:** Açıklama başındaki ad/kurum, `GÖNDEREN:` / `ALICI:` alanları veya `FAST - KİŞİ ADI - ...` biçimlerinden otomatik belirlenir.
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
```

`.env` dosyasını açarak JWT gizli anahtarını ve ilk kurulum yönetici bilgilerini düzenleyin:

```env
JWT_SECRET_KEY="uzun-ve-rastgele-bir-anahtar"
ADMIN_EMAIL="admin@buildledger.example"
ADMIN_PASSWORD="ChangeMe2026!"
```

> **İsteğe Bağlı (Önceden Hash'lenmiş Şifre):** `.env` dosyasında düz metin yerine doğrudan `bcrypt` hash kullanmak için aşağıdaki komutu çalıştırıp çıktıyı `ADMIN_PASSWORD_HASH` alanına yazabilirsiniz:
>
> ```bash
> .venv/bin/python3 -c "import bcrypt; print(bcrypt.hashpw(b'YeniGucluSifreniz', bcrypt.gensalt()).decode())"
> ```
>
> Giriş yaptıktan sonra sol menüdeki **Şifre** bölümünden parolanızı dilediğiniz zaman güncelleyebilirsiniz.

### 2. Bağımlılıkları Kurun ve Arayüzü Derleyin

```bash
python3 -m venv .venv
.venv/bin/python3 -m pip install -r backend/requirements.txt
npm --prefix frontend install
npm --prefix frontend run build
```

### 3. Uygulamayı Başlatın

* **macOS / Linux:**
  ```bash
  ./start.sh
  ```
* **Windows:**
  Proje dizinindeki `start.bat` dosyasına çift tıklayın.

Başlatıcılar Python bağımlılıklarını gerektiğinde kurar. Mevcut fakat eksik bir `.venv` klasörü otomatik silinmez; içindeki veriler korunur ve ortamı düzeltmeniz veya kendiniz kaldırmanız istenir.

Uygulama ayağa kalktığında tarayıcınızdan şu adrese gidin:
* **Adres:** `http://127.0.0.1:8000`
* **Varsayılan Demo Giriş:** `admin@buildledger.example` / `ChangeMe2026!` *(İlk çalıştırmada anonim örnek şantiye ve daire verileri otomatik olarak oluşturulur.)*

---

## Geliştirme Modu (Hot-Reload)

Backend ve frontend'i geliştirme modunda ayrı terminallerde çalıştırmak için:

```bash
# Terminal 1 — Backend (Port 8000)
.venv/bin/uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

```bash
# Terminal 2 — Frontend (Port 5173)
npm --prefix frontend run dev
```

---

## Otomatik Testler

PDF ayrıştırıcı, `401` güvenlik koruması, mükerrer kayıt engeli, şantiye izolasyonu ve RBAC yetki testlerini çalıştırmak için:

```bash
PYTHONPATH=backend .venv/bin/pytest -v backend/tests
```

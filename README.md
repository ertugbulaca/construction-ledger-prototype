# Build Ledger — İnşaat & Şantiye Yönetim Paneli

Gerçek **SQLite (SQLAlchemy 2.0)** veritabanı, sunucu taraflı **bcrypt + HttpOnly JWT cookie** kimlik doğrulaması, **Garanti BBVA formatlı PDF banka ekstresi ayrıştırıcısı (`pdfplumber`)**, mükerrer kayıt koruması, çoklu şantiye izolasyonu ve değişiklik geçmişi özelliklerine sahip tam teşekküllü web uygulaması.

---

## Özellikler

- **Genel Bakış:** Canlı 4 KPI kartı (*Toplam Tahsilat*, *Şantiye Gider & Çıkış*, *Net Banka Bakiyesi*, *Aktif Sözleşme / Daire*), şantiye verilerinden dinamik hesaplanan aylık nakit akışı grafiği, 5 durumlu daire dağılımı ve son hareketler tablosu.
- **Şantiyeler & Daireler:** Çoklu şantiye oluşturma/düzenleme/silme, durum filtreleri (`Tümü`, `Peşinat Alındı`, `Taksitli`, `Satılık`, `Rezerve`, `Hak Sahibi`), kat bazlı interaktif kat planı, yeni daire ekleme, daire detay/sözleşme/tahsilat işleme ve silme.
- **Tahsilat & Gider Takibi:** Tip (`Tümü`/`Giren`/`Çıkan`), kategori ve arama filtreleri; manuel gelir/gider ekleme, düzenleme ve silme (daire bağlantılı gelir silindiğinde dairenin ödenen tutarı otomatik güncellenir).
- **Sunucu Taraflı PDF Banka Ekstresi Okuma & Arşivleme:**
  - Yüklenen PDF backend'de `pdfplumber` ile ayrıştırılır ve önce düzenlenebilir önizleme tablosu sunulur (**onay olmadan bilançoya yazılmaz**).
  - Tarih (`GG.AA.YYYY` → ISO), ilk `-` öncesi **Kişi / Kurum Adı**, etiket, `+`/`-` gelir-gider yönü ve Türk sayı formatı (`221.050,00 TL` → `Decimal`) otomatik ayrıştırılır.
  - **Mükerrer Kayıt Kontrolü:** Aynı tarih + yön + tutar + açıklamaya sahip işlemler SHA-256 parmak iziyle tespit edilip çift yazımı engellenir.
  - Orijinal PDF dosyaları şantiye arşivinde saklanır; sonradan indirilebilir veya (isteğe bağlı olarak bağlı işlemleriyle birlikte) silinebilir.
- **Müşteriler & Hak Sahipleri:** Şantiyeye ait sözleşme ve tahsilat cari kartları.
- **Değişiklik Geçmişi (Audit Log):** Her şantiyenin ekleme, düzenleme, silme ve PDF aktarım kayıtları izole olarak tutulur.
- **Gerçek Güvenlik & Kullanıcı Yönetimi:**
  - Şifreler `bcrypt` ile hash'lenerek saklanır; giriş sonrası `HttpOnly`, `SameSite=Lax` imzalı JWT cookie (`bl_session`) verilir.
  - Oturumsuz tüm `/api/*` endpoint'leri `401 Unauthorized` döner.
  - 5 modül yetkisi (`viewBankBalance`, `viewPrices`, `addExpense`, `editApartments`, `manageUsers`) hem backend hem arayüzde denetlenir.

---

## Kurulum ve Başlatma

### 1. Ortam Değişkenlerini Ayarlama

```bash
cp .env.example .env
```

`.env` içinden JWT gizli anahtarını ve ilk kurulum yönetici bilgilerini düzenleyin:

```env
JWT_SECRET_KEY="uzun-ve-rastgele-bir-anahtar"
ADMIN_EMAIL="admin@buildledger.example"
ADMIN_PASSWORD="ChangeMe2026!"
```

> **Önceden Hash'lenmiş Şifre:** `.env` içinde düz metin yerine bcrypt hash tutmak için:
> ```bash
> .venv/bin/python3 -c "import bcrypt; print(bcrypt.hashpw(b'YeniGucluSifreniz', bcrypt.gensalt()).decode())"
> ```
> Üretilen hash'i `ADMIN_PASSWORD_HASH` alanına yazabilirsiniz. Giriş yaptıktan sonra sol menüdeki **Şifre** butonundan şifrenizi dilediğiniz zaman değiştirebilirsiniz.

### 2. Bağımlılıkları Kurma ve Frontend'i Derleme

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
npm --prefix frontend install
npm --prefix frontend run build
```

### 3. Uygulamayı Başlatma

**macOS / Linux:**
```bash
./start.sh
```

**Windows:**
- `start.bat` dosyasına çift tıklayın (Python 3 ve ilk kurulumda frontend derlemesi için Node.js gerektirir).

Tarayıcıdan açın:
- **Adres:** `http://127.0.0.1:8000`
- **Varsayılan Demo Giriş:** `admin@buildledger.example` / `ChangeMe2026!` *(ilk kurulumda anonim örnek şantiye ve daire verileri otomatik yüklenir)*

### 4. Geliştirme Modu (Hot-Reload)

```bash
# Terminal 1 — Backend (8000)
.venv/bin/uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000

# Terminal 2 — Frontend (5173)
npm --prefix frontend run dev
```

---

## Otomatik Testler

Anonim örnek PDF ayrıştırıcı testlerini, `401` güvenlik korumasını, mükerrer kayıt engelini, şantiye izolasyonunu, RBAC izinlerini ve silme senaryolarını çalıştırmak için:

```bash
PYTHONPATH=backend .venv/bin/pytest -v backend/tests
```

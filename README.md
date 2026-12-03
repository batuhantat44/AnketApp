# Kararsızım

Kararsız kaldığın konularda diğer kullanıcıların fikrini anketle öğren. Django + saf HTML/CSS/JS, veritabanı Supabase Postgres, deployment Vercel.

## Yerel kurulum

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env        # sonra .env içini doldur
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

`DATABASE_URL` boş bırakılırsa yerel SQLite (`db.sqlite3`) kullanılır.

## Supabase (Postgres)

Uygulama Supabase'i yalnızca yönetilen PostgreSQL olarak kullanır (Supabase Auth/SDK yok).

1. Supabase panelinde **Connect** bölümünden bağlantı adreslerini al. Şifreyi yalnızca yerel `.env` dosyasına yaz; `.env` commit edilmez.
2. **Uygulama (Vercel) için:** transaction pooler, port `6543`:
   `postgresql://postgres.<proje-ref>:<ŞİFRE>@<bölge>.pooler.supabase.com:6543/postgres`
3. **Migration için (yerelden):** session pooler, port `5432` (IPv4 ile çalışır; direkt `db.<ref>.supabase.co` adresi IPv6 gerektirir ve birçok ağda ulaşılamaz). Aynı adres, yalnızca port `5432`.
   `DATABASE_URL`'i geçici olarak bu adresle `.env` içine yazıp çalıştır:

   ```powershell
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py enable_rls
   ```
4. Ayarlar (`config/settings.py`) Postgres'te otomatik olarak `CONN_MAX_AGE=0`, `DISABLE_SERVER_SIDE_CURSORS=True` ve `sslmode=require` kullanır.

### Güvenlik: Row Level Security (RLS)

Django tabloları `public` şemada oluşur ve Supabase **Data API (PostgREST)** açıkken `anon` anahtarıyla erişilebilir olabilir. RLS kapalıysa `accounts_user` tablosundaki e-postalar ve şifre hash'leri dışarı sızabilir.

- Her `migrate` sonrası `manage.py enable_rls` çalıştır: tüm tablolarda RLS'i politikasız açar. Django'nun bağlandığı `postgres` rolü RLS'i bypass ettiği için uygulama çalışmaya devam eder, Data API ise hiçbir satır göremez.
- Alternatif/ek olarak Supabase panelinden **Settings → API** altında Data API tamamen kapatılabilir.
- Yeni tablo ekleyen her migration'dan sonra komutu tekrar çalıştır.

## Vercel'e deploy

1. Repoyu GitHub'a pushla, Vercel'de **Add New → Project** ile içe aktar. Framework: **Other**; build/output ayarlarına dokunma. `vercel.json` tüm istekleri `api/index.py`'ye (Django WSGI `app`) yönlendirir, Python bağımlılıkları `requirements.txt`'ten kurulur.
2. **Settings → Environment Variables** altında şunları gir (değerleri sen belirlersin, repoya yazma):

   | Değişken | Değer |
   |---|---|
   | `SECRET_KEY` | uzun rastgele bir metin (`python -c "import secrets; print(secrets.token_urlsafe(50))"`) |
   | `DEBUG` | `False` |
   | `DATABASE_URL` | Supabase **transaction pooler** adresi (port `6543`) |
   | `ALLOWED_HOSTS` | `.vercel.app` (özel alan adı varsa onu da ekle, virgülle) |
   | `CSRF_TRUSTED_ORIGINS` | `https://*.vercel.app` (özel alan adı varsa `https://alanadi.com`) |

3. `DEBUG=False` iken `SECRET_KEY` yoksa uygulama bilerek açılmaz. Bu modda çerezler yalnızca HTTPS ile gönderilir (`SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`).
4. Migration'ları Vercel çalıştırmaz; yerelden session pooler ile uygula (yukarıdaki Supabase bölümü).

### Statik dosyalar

Statik dosyalar WhiteNoise ile `staticfiles/` klasöründen sunulur. Bu klasör **commit edilir**. `static/` altındaki CSS/JS değişince deploy öncesi yeniden üret ve commit et:

```powershell
.\.venv\Scripts\python.exe manage.py collectstatic --noinput
```

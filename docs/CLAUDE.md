# Kararsızım — Proje Rehberi (Claude Code için)

> Bu dosya projenin tek kaynağıdır. Her fazın başında bu dosyayı oku, **yalnızca istenen fazı** yap, fazı bitirince dur ve özet ver. Sonraki faza kendiliğinden geçme.

## 1. Proje Özeti

**Proje adı:** Kararsızım

**Amaç:** Kullanıcıların kararsız kaldıkları konularda diğer kullanıcıların fikrini anketle öğrenmesi.
Örnek anketler: "Bugün spora mı gitsem?", "Arkadaşlarla kahve mi içsem?"

**Temel kurallar**
- Bir anketin **en az 2, en fazla 4 seçeneği** olur.
- Anket oluşturmak için **giriş yapmak zorunludur**.
- Anketleri görmek ve oylamak için giriş gerekmez (bkz. "Verilen Kararlar").
- Kayıt olurken **e-posta + kullanıcı adı + şifre** istenir.
- Anketlerde ve her yerde yalnızca **kullanıcı adı** görünür. E-posta asla herkese açık gösterilmez.

**Hedef:** Önce çalışan bir **prototip**. Karmaşık teknoloji, gereksiz kütüphane ve erken optimizasyon yok.

## 2. Teknoloji Yığını (değiştirme)

| Katman | Teknoloji |
|---|---|
| Backend | Python + Django |
| Veritabanı | Supabase (yalnızca yönetilen PostgreSQL olarak; Supabase Auth/SDK kullanılmayacak) |
| Frontend | Saf HTML + CSS + JavaScript (React/Vue/Tailwind/Bootstrap yok), **aynı repo içinde** |
| Deployment | Vercel (Python serverless) |

**Yasak / gereksiz:** Django REST Framework, Celery, Redis, Docker, npm/webpack, frontend framework'leri. Gerekirse sonraya bırak.

## 3. Verilen Kararlar (prototip için)

1. **Kimlik doğrulama Django'nun kendi sistemidir** (`AbstractUser` genişletmesi, session tabanlı). Supabase sadece Postgres'tir.
2. **Frontend, Django template'leri + statik CSS/JS** ile sunulur. Ayrı bir frontend klasörü/build adımı yok. Dinamik kısımlar (oy verme, sonuç güncelleme) `fetch` ile küçük JSON endpoint'lerine gider.
3. **Oylama misafire açık:** Giriş yapmış kullanıcı için tekrar oy `user` ile, misafir için `session_key` ile engellenir. Bir kişi bir ankette **bir kez** oy verir. (İleride "oylamak için giriş şart" istenirse tek satırlık bir kontrol değişikliğidir.)
4. **Oy değiştirme yok** (prototip). Oy verildiyse sonuçlar gösterilir.
5. **Sonuçlar** oy verdikten sonra (veya oy vermese de "sonuçları gör" ile) yüzde + oy sayısı olarak gösterilir.
6. **Dil:** Arayüz Türkçe. Kod, değişken ve dosya adları İngilizce.

## 4. Veri Modeli

```
User (AbstractUser'dan türer)
  - username   (benzersiz, 3-20 karakter, harf/rakam/_ )
  - email      (benzersiz, zorunlu)
  - password
  → USERNAME_FIELD = "username"  (girişte e-posta VEYA kullanıcı adı kabul edilebilir)

Poll
  - id
  - author      → FK User (on_delete=CASCADE)
  - question    (CharField, max 200)
  - created_at  (auto_now_add)
  - is_active   (BooleanField, default True)

Option
  - id
  - poll        → FK Poll (related_name="options", CASCADE)
  - text        (CharField, max 100)
  - order       (PositiveSmallIntegerField)

Vote
  - id
  - poll        → FK Poll
  - option      → FK Option
  - user        → FK User, null=True, blank=True
  - session_key (CharField, null=True, blank=True)
  - created_at
  Kısıtlar: (poll, user) benzersiz [user doluysa], (poll, session_key) benzersiz [session_key doluysa]
```

**Doğrulama (hem form/serializer hem model seviyesinde):**
- Seçenek sayısı 2–4 arası; boş ya da aynı metinli seçenek olamaz.
- Soru boş olamaz.
- `option` mutlaka ilgili `poll`'a ait olmalı.

## 5. Sayfalar ve Endpoint'ler

| URL | Açıklama | Giriş gerekir mi |
|---|---|---|
| `/` | Anket akışı (en yeniden eskiye), sayfalama | Hayır |
| `/poll/<id>/` | Anket detayı + oylama + sonuçlar | Hayır |
| `/poll/new/` | Anket oluşturma formu (2-4 seçenek, JS ile seçenek ekle/çıkar) | **Evet** |
| `/register/` | Kayıt (e-posta, kullanıcı adı, şifre, şifre tekrar) | Hayır |
| `/login/` | Giriş | Hayır |
| `/logout/` | Çıkış (POST) | Evet |
| `/me/` | Kendi açtığım anketler | Evet |
| `POST /api/poll/<id>/vote/` | JSON: `{"option_id": 3}` → güncel sonuçları döner | Hayır |
| `GET /api/poll/<id>/results/` | JSON sonuçlar | Hayır |

Giriş yapmamış kullanıcı `/poll/new/`'e gidince `/login/?next=/poll/new/`'e yönlendirilir.

## 6. Klasör Yapısı (hedef)

```
kararsizim/
├── CLAUDE.md                 # bu dosya
├── manage.py
├── requirements.txt
├── vercel.json
├── .env.example
├── .gitignore
├── api/
│   └── index.py              # Vercel giriş noktası (Django WSGI app)
├── config/                   # Django proje ayarları
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── accounts/                 # User modeli, register/login/logout
├── polls/                    # Poll, Option, Vote, view'lar, API
├── templates/
│   ├── base.html
│   ├── accounts/
│   └── polls/
└── static/
    ├── css/style.css
    └── js/
        ├── poll_form.js      # seçenek ekle/çıkar (2-4)
        └── vote.js           # fetch ile oy verme + sonuç çubukları
```

## 7. Ortam Değişkenleri (`.env.example`)

```
SECRET_KEY=
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,.vercel.app
DATABASE_URL=            # Supabase Postgres bağlantı adresi (pooler)
CSRF_TRUSTED_ORIGINS=https://*.vercel.app
```

`.env` dosyası **asla** commit edilmez. Gerçek anahtar/şifre hiçbir dosyaya yazılmaz.

## 8. Genel Kurallar

- Kod sade ve okunabilir olsun; her fonksiyon tek iş yapsın. Gereksiz soyutlama yok.
- Güvenlik: CSRF korumasını kapatma, `|safe` kullanma, ham SQL yazma, şifreyi düz saklama. Django'nun varsayılan şifre hash'ini kullan.
- Her fazın sonunda: kod çalışır durumda olmalı (`python manage.py check` temiz), kısa bir "ne yaptım / nasıl test edilir" özeti ver.
- Yeni paket eklemeden önce gerekçesini söyle. İzinli paketler: `django`, `psycopg2-binary`, `dj-database-url`, `python-dotenv`, `whitenoise`.
- Her faz sonunda git commit önerisi ver (mesaj Türkçe/İngilizce fark etmez, kısa olsun).

---

# FAZLAR

Her faz ayrı bir oturumda/promptla yaptırılacak. Bir fazı bitirmeden diğerine geçme.

## FAZ 1 — Proje iskeleti ve yerel çalışma

**Hedef:** Boş ama çalışan Django projesi, yerel SQLite ile açılıyor.

**Yapılacaklar**
1. Sanal ortam, `requirements.txt`, `.gitignore`, `.env.example` oluştur.
2. `config` projesi ve `accounts`, `polls` uygulamalarını oluştur.
3. `settings.py`: `.env`'den okuma, `TEMPLATES` için `templates/`, `STATICFILES_DIRS` için `static/`, `LANGUAGE_CODE="tr"`, `TIME_ZONE="Europe/Istanbul"`. `DATABASE_URL` yoksa SQLite'a düş (yerel geliştirme için).
4. `templates/base.html`: üst menü (logo "Kararsızım", Anketler, Anket Aç, Giriş/Kayıt veya kullanıcı adı + Çıkış), mobil uyumlu temel yerleşim.
5. `static/css/style.css`: sade, temiz, mobil öncelikli stil (CSS değişkenleri ile renkler).
6. Ana sayfa şimdilik "Merhaba Kararsızım" göstersin.

**Bitiş kriteri:** `python manage.py runserver` ile `/` açılıyor, CSS yükleniyor.

## FAZ 2 — Kullanıcı sistemi (kayıt / giriş)

**Hedef:** E-posta + kullanıcı adı + şifre ile kayıt, giriş, çıkış.

**Yapılacaklar**
1. `accounts.User` (`AbstractUser`'dan): e-posta benzersiz ve zorunlu. `AUTH_USER_MODEL` ayarla **(ilk migration'dan önce!)**.
2. Kullanıcı adı doğrulaması: 3-20 karakter, harf/rakam/alt çizgi, büyük-küçük harf duyarsız benzersiz.
3. `/register/`, `/login/`, `/logout/` (POST) sayfaları, Türkçe hata mesajları.
4. Giriş: kullanıcı adı **veya** e-posta + şifre ile.
5. Menüde giriş durumuna göre doğru bağlantılar görünsün. Yalnızca kullanıcı adı gösterilsin.
6. Kayıt sonrası otomatik giriş, `/`'a yönlendirme.

**Bitiş kriteri:** Kayıt ol → çıkış yap → tekrar giriş yap akışı çalışıyor; aynı e-posta/kullanıcı adı ikinci kez alınamıyor.

## FAZ 3 — Anket oluşturma ve listeleme

**Hedef:** Giriş yapan kullanıcı anket açabiliyor, herkes anketleri görebiliyor.

**Yapılacaklar**
1. `Poll` ve `Option` modelleri + migration (Bölüm 4).
2. `/poll/new/`: `@login_required`. Soru alanı + başlangıçta 2 seçenek alanı. `poll_form.js` ile "+ Seçenek ekle" (en fazla 4) ve "Kaldır" (en az 2) butonları. Sunucu tarafında da 2–4 kuralı doğrulanır (JS'e güvenme).
3. `/` ana sayfa: anketler yeniden eskiye, sayfa başına 10, "Sonraki/Önceki" sayfalama. Her kart: soru, açan kişinin **kullanıcı adı**, ne zaman açıldığı, seçenek sayısı.
4. `/poll/<id>/`: soru ve seçenekler gösterilir (henüz oylama yok).
5. `/me/`: kullanıcının kendi anketleri.
6. Anketi sadece sahibi silebilsin (basit POST butonu + onay).

**Bitiş kriteri:** Giriş yapmadan `/poll/new/` login'e atıyor; 1 veya 5 seçenekle anket kaydedilemiyor; 2-4 seçenekle kaydediliyor ve listede görünüyor.

## FAZ 4 — Oylama ve sonuçlar

**Hedef:** Herkes bir ankette bir kez oy verebiliyor, sonuçları canlı görüyor.

**Yapılacaklar**
1. `Vote` modeli + benzersizlik kısıtları + migration.
2. `POST /api/poll/<id>/vote/`: JSON alır, seçeneğin ankete ait olduğunu doğrular, tekrar oyu engeller (girişliyse `user`, değilse `session_key`; session yoksa oluştur), güncel sonuçları JSON döner. Hatalar anlamlı HTTP kodu + Türkçe mesaj ile (400/409).
3. `GET /api/poll/<id>/results/`: her seçenek için `count` ve `percent`, ayrıca toplam oy.
4. `vote.js`: seçeneğe tıklayınca `fetch` ile oy ver (CSRF token ile), sayfayı yenilemeden yüzdelik çubukları göster. Daha önce oy verdiyse seçtiği seçenek vurgulansın.
5. Ana sayfadaki kartlarda toplam oy sayısı görünsün.

**Bitiş kriteri:** Aynı tarayıcıdan ikinci oy reddediliyor; giriş yapmış kullanıcı farklı tarayıcıdan da ikinci oy veremiyor; yüzdeler toplamı ~100.

## FAZ 5 — Supabase bağlantısı

**Hedef:** Uygulama Supabase Postgres üzerinde çalışıyor.

**Yapılacaklar**
1. `DATABASE_URL` ile `dj-database-url` kullan. Vercel serverless için **Supabase pooler (transaction mode, port 6543)** adresini kullan; `CONN_MAX_AGE=0` ve `DISABLE_SERVER_SIDE_CURSORS=True` ayarla. SSL zorunlu.
2. Migration'lar Supabase'e uygulanır (`python manage.py migrate`, yerelden pooler yerine direkt bağlantı adresiyle çalıştırmak daha güvenli olabilir — hangisini kullandığını yaz).
3. Supabase tablolarında Row Level Security: Django tabloya doğrudan bağlandığı için prototipte dokunma, ama README'ye "Supabase Data API herkese açıkken tablolar RLS ile korunmalı / Data API kapatılabilir" notunu ekle.
4. Yerelde Supabase ile test et: kayıt, anket, oy.

**Bitiş kriteri:** Supabase panelinde tablolarda veriler görünüyor.

> Not: Supabase proje URL'sini ve DB şifresini kullanıcıdan iste; kod/commit içine yazma.

## FAZ 6 — Vercel deployment

**Hedef:** Canlı bir adreste çalışan prototip.

**Yapılacaklar**
1. `api/index.py`: Django WSGI uygulamasını `app` olarak dışa aç.
2. `vercel.json`: tüm istekleri `api/index.py`'ye yönlendiren `rewrites`; Python runtime ayarı.
3. Statik dosyalar için `whitenoise` + `collectstatic` (build sırasında çalışacak şekilde `STATIC_ROOT` ve gerekli build komutu). Vercel'de statik dosyaların 404 vermediğini doğrula.
4. `settings.py`: `DEBUG` env'den, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, production'da `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`.
5. Vercel ortam değişkenleri: `SECRET_KEY`, `DEBUG=False`, `DATABASE_URL`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`. (Değerleri kullanıcı kendisi girer.)
6. `README.md`: yerel kurulum + deploy adımları (Türkçe, kısa).

**Bitiş kriteri:** Canlı URL'de kayıt, anket açma ve oylama çalışıyor; CSS/JS yükleniyor.

## FAZ 7 — (Opsiyonel) Cilalama

Sadece prototip çalıştıktan sonra, kullanıcı isterse:
- Anketlere süre/bitiş tarihi, anket kapatma
- Basit spam sınırı (kullanıcı başına günlük anket limiti)
- "Oyumu değiştir"
- Paylaşım bağlantısı butonu
- Basit testler (`polls/tests.py`: 2–4 seçenek kuralı, tekrar oy engeli)

---

## Her Faz İçin Başlangıç Promptu (kopyala-yapıştır)

```
CLAUDE.md dosyasını oku. Şimdi sadece FAZ <N>'i uygula. Diğer fazlara dokunma.
Bitirince: ne yaptığını, nasıl test edeceğimi ve önerdiğin commit mesajını yaz, sonra dur.
```

# Vadi Dağ Evi

[**Canlı demoyu AWS Amplify’da aç ↗**](https://vadi-dag-evi.amplify.app/)

[Vercel bağlantısı ↗](https://vadi-dag-evi.vercel.app/)

AWS Fırat Front-End Hackathon için hazırlanan statik konaklama konsepti. Açılışta kaydırmaya başlayarak dağ evinden gece sahnesine uzanan rotayı takip edebilirsin. Rezervasyon formu, örnek verilerle tarayıcıda çalışan bir demodur.

Site, 4 videodan çıkarılan **555 karelik tek bir zincir** oynatıyor. Kaydırdıkça kamera
dağ evinden terasa, ormana, çayıra ve yıldızlı geceye ilerliyor.

## Klasör

```
index.html          ← sitenin giriş dosyası
frames/
  hd/0001..0555.webp   1440x810, masaüstü
  sd/0001..0555.webp    960x540, mobil / yavaş bağlantı
  manifest.json        kare sayısı + sahne sınırları
  poster.jpg           ilk görüntü
tools/              ← kareleri yeniden üreten betikler
```

## Yerelde açma

`index.html` dosyasını çift tıklayıp açmak **kareleri yüklemez** (tarayıcılar `file://` üzerinden `fetch` yapmaz).
Klasörde şunu çalıştırın:

```
python3 -m http.server 8000   →   http://localhost:8000
```

Projede bir build adımı yoktur. Canlı demo Vercel üzerinde yayında.

## AWS'ye yayınlama (S3 + CloudFront)

```
aws s3 sync . s3://BUCKET --exclude "tools/*" --exclude "onizleme.html" --exclude "README.md" \
  --exclude "frames/*" --cache-control "no-cache"
aws s3 sync frames s3://BUCKET/frames --cache-control "public,max-age=31536000,immutable" \
  --content-type image/webp --exclude "*.json" --exclude "*.jpg"
aws s3 cp frames/manifest.json s3://BUCKET/frames/manifest.json --cache-control "no-cache"
aws s3 cp frames/poster.jpg   s3://BUCKET/frames/poster.jpg   --cache-control "public,max-age=86400"
```

* CloudFront'ta S3'ü origin yapın (OAC önerilir), varsayılan kök nesnesi `index.html`.
* Kareler değişirse dosya adlarına sürüm ekleyin ya da CloudFront'ta `/frames/*` için invalidation açın.
* Toplam boyut: `hd` ≈ 34 MB, `sd` ≈ 21 MB. Ziyaretçi yalnızca kendi cihazına uygun seti indirir.
  Sayfa, açılış için ~65 anahtar kare yükler; kalanı kaydırma konumuna en yakın olandan başlayarak arka planda gelir.

## İçeriği değiştirme

* Metinler `index.html` içinde `<section class="beat">` blokları. **Tüm adres, telefon, rota ve rakamlar örnek veridir.**
* Bir metnin hangi karede görüneceği `data-a` / `data-b` ile verilir: `sahne:oran`
  (ör. `forest:0.42` = orman sahnesinin %42'si). Sahneler: `lodge`, `forest`, `meadow`, `night`.
* Kaydırma uzunluğu: CSS'te `--screens` (varsayılan 10 ekran boyu). Artırırsanız hareket yavaşlar.
* Rezervasyon formu şu an yalnızca ekranda doğrulama ve onay mesajı gösterir. Gerçek gönderim için
  API Gateway + Lambda + SES gibi bir uç nokta bağlayın (`form.addEventListener('submit', …)`).
* Yazı tipleri Google Fonts'tan gelir (Cormorant Garamond + Manrope). Yüklenemezse sistem yazı tiplerine düşer.

## Kareleri yeniden üretme

```
pip install pillow numpy      # ffmpeg de kurulu olmalı
python3 tools/build_frames.py <videolar_klasoru> frames
python3 tools/make_single.py . onizleme.html
```

`build_frames.py` içindeki `CHAIN` listesi sahne sırasını, `FPS` kare sıklığını, `HD`/`SD` boyut ve kaliteyi belirler.
Betik her videodan üst/alt siyah bantları kırpar, sahne sınırlarına kısa bir geçiş koyar.

## Teknik notlar

* Kareler `<canvas>` üzerine çizilir; ara değerlerde iki kare karıştırılarak 18 kare/sn kaynak akıcı görünür.
* Bellek için yalnızca bulunulan konumun çevresindeki ~50–70 kare çözülmüş tutulur.
* `prefers-reduced-motion` açıksa yumuşatma ve metin animasyonları kapanır.
* Test edilen ekranlar (Chromium): 1440×900, 1280×720, 768×1024, 390×844, 360×640. Hiçbirinde yatay taşma yok.

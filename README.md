# SÖZLÜK USTASI – Türkçe Kelime Bilgi Yarışması

Türk Dili ve Edebiyatı dersi için geliştirilmiş; **PyQt6**, **SQLite**, **JSON** ve **Requests** teknolojilerini kullanan, tamamen Türkçe, modern arayüzlü masaüstü kelime bilgi yarışması uygulamasıdır.

---

## Proje Dosya Yapısı ve Modül Görevleri

```
SozlukUstasi/
├── main.py                      # Uygulama başlangıç noktası (QApplication ve MainWindow başlatır)
├── requirements.txt             # Gerekli Python paketleri
├── data/
│   ├── words.json               # Özenle seçilmiş 126 edebiyat/sınav odaklı temel kelime (örnek cümle ve eş anlamlılarıyla)
│   └── sozluk_paketi.json.gz    # 21.500+ TDK sözlük kelimesini içeren sıkıştırılmış büyük kelime paketi
├── database/
│   ├── database.py              # 50.000+ kelimeye ölçeklenen indeksli SQLite yöneticisi (times_shown, JSON/CSV toplu aktarım)
│   └── sozluk.db                # Kalıcı SQLite veritabanı dosyası (ilk açılışta otomatik oluşturulur)
├── core/
│   ├── quiz_engine.py           # Yarışma akışı, en az görülen kelimelerden rastgele seçim ve zaman aşımı değerlendirme
│   ├── word_manager.py          # Ölçeklenebilir kelime seçimi, otomatik Türkçe yazım hatası üretici ve JSON/CSV yükleme
│   ├── scoring.py               # Temel puan (+1) ve seri bonus (+2 / +5 / +10) hesaplama motoru
│   ├── achievements.py          # 7 adet başarının kazanılma koşullarını kontrol eden sistem
│   ├── tdk_manager.py           # TDK veri bütünlüğü doğrulama ve https://sozluk.gov.tr erişim kontrolü
│   └── sound_manager.py         # Ses efektlerini asenkron çalan yönetici
├── ui/
│   ├── theme.py                 # Koyu ve Açık masaüstü tema renk paletleri ve QSS stilleri
│   ├── main_window.py           # Ana pencere, animasyonlu sayfa geçişleri ve animasyonlu başarı bildirimi
│   ├── home_page.py             # 6 kartlı ana menü ve TDK sözlük durumu
│   ├── quiz_setup_page.py       # Zorluk seviyesi (Kolay/Orta/Zor) ve soru sayısı (10/15/20/30) seçimi
│   ├── quiz_page.py             # Zamanlayıcılı yarışma ekranı (Kelimenin Anlamı ve Doğru Yazılışı)
│   ├── result_page.py           # Detaylı yarışma sonucu, doğru/yanlış listeleri ve doğru cevaplar
│   ├── learning_page.py         # Süresiz öğrenme modu (anlam, köken, tür, örnek cümle, eş anlamlılar)
│   ├── statistics_page.py       # Grafikli istatistikler, mod başarı oranları ve yarışma geçmişi
│   ├── achievements_page.py     # Kazanılan ve kilitli başarı rozetleri ekranı
│   └── settings_page.py         # Tema, ses, soru süresi, TDK kontrolü, sıfırlama ve hakkında sayfası
└── assets/
    ├── icons/app_icon.svg       # Uygulama ikonu
    ├── sounds/                  # Doğru, yanlış, bonus, zaman aşımı ve başarı ses efektleri (.wav)
    └── fonts/                   # Özel yazı tipi klasörü
```

---

## Kurulum ve Çalıştırma (Windows 10 / Windows 11)

1. Proje klasörüne geçin:
   ```powershell
   cd SozlukUstasi
   ```
2. Sanal ortam oluşturun ve etkinleştirin:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Bağımlılıkları yükleyin:
   ```powershell
   pip install -r requirements.txt
   ```
4. Uygulamayı başlatın:
   ```powershell
   python main.py
   ```

---

## Windows için EXE Dosyasına Dönüştürme (PyInstaller)

Uygulamayı bağımsız bir Windows çalıştırılabilir dosyasına (`.exe`) dönüştürmek için **PyInstaller** kullanabilirsiniz:

1. PyInstaller'ı yükleyin:
   ```powershell
   pip install pyinstaller
   ```
2. EXE dosyasını oluşturun:
   ```powershell
   pyinstaller --noconfirm --windowed --name "SozlukUstasi" `
     --add-data "data;data" `
     --add-data "assets;assets" `
     main.py
   ```
   - Oluşturulan uygulama `dist/SozlukUstasi/SozlukUstasi.exe` konumunda hazır olacaktır.
   - Tek dosya (portable) EXE tercih ederseniz `--onedir` yerine `--onefile` ekleyebilirsiniz (`dist/SozlukUstasi.exe`).

---

## TDK Veri Kaynağı Hakkında Not

Türk Dil Kurumu'nun (`https://sozluk.gov.tr`) dış uygulamalar için herkese açık, belgelenmiş bir resmi REST API'si bulunmamaktadır. Bu nedenle uygulama, TDK erişim ve kullanım koşullarına uygun olarak **TDK Güncel Türkçe Sözlük** esas alınarak hazırlanmış yerel `data/words.json` ve `database/sozluk.db` veritabanını çevrimdışı kullanır. Ayarlar ekranından `sozluk.gov.tr` web kaynağına erişim durumu ayrıca kontrol edilebilir.

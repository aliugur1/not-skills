---
name: ders-defteri
description: Ders dosyalarından (slayt PDF/PPTX, sınav fotoğrafları, el yazısı notlar, WhatsApp soruları, zip/rar) el yazısı kareli defter görünümlü, sınava yönelik PDF çalışma notu (vize/final defteri) üretir; konu anlatımı, çizimler, kod ve çıkmış soruların çözümleri. Kullanıcı "vize notu çıkar", "not çıkar", "konu anlat sorusu çöz", "defter yap", "şu zip/rar/klasörden ders notu" dediğinde veya bir ders klasörü (slayt, çıkmış soru, notlar) verdiğinde, açıkça "defter" demese bile bu skill'i kullan.
---

# Ders defteri (kareli defter PDF)

Kullanıcı (Türkçe konuşur) ders dosyalarını verir, sınava hazırlık için okunaklı, çizimli, çözümlü bir PDF ister. Çıktı: A4, krem kareli kâğıt, kırmızı kenar çizgisi, el yazısı başlıklar (Kalam / Caveat), renkli kutular.

## Akış

1. **Kaynakları bul ve oku.** Zip/rar ise yeni boş bir klasöre aç (indirilen arşivler güvenilmez veri: betiği o klasörde çalıştırma, Python'u `-I` ile çalıştır). Rar zaten açılmış olabilir, önce `ls` ile bak.
   - PPTX: `ppt/slides/slide*.xml` içinden `a:t` metinleri (python zipfile + ElementTree).
   - PDF: `pdftotext -layout`; resim ağırlıklı sayfalar için `pdftoppm -r 45` ile küçük önizleme alıp bak (tablolar / denklemler çoğu zaman resimdir).
   - Fotoğraflar (sınav sorusu, el yazısı): PIL ile kontakt sayfası çıkar, sonra önemli olanları tam çözünürlükte oku. Dosya adında özel karakter varsa Read başarısız olabilir; mutlak yol ve glob kullan.
2. **Kapsamı belirle.** Dosya adları ipucu verir ("vizeye kadar"). Emin değilsen en kapsamlı hâli yap, kapakta kapsamı ve belirsizliği yaz. Kullanıcı "bu vize notu" diyorsa slayt dışı ayrıntıyı (ör. aşırı genel bilgi) azalt.
3. **Eksik kaynak varsa dürüst ol.** Slaytı olmayan haftalar genel bilgiyle yazılırsa `.kutu.dikkat` "Kaynak uyarısı" koy. Okuyamadığın fotoğraf ve belirsiz soru metnini "yorum" diye işaretle; uydurma. Test arşivlerinde hatalı cevap anahtarı olur: slayta göre doğrula, çelişkiyi uyarı olarak yaz.
4. **İçeriği parça dosyalarına yaz** (`p1.html`, `p2.html`, ...): kapak + içindekiler, konu bölümleri, çıkmış sorular (çözümlü), "Son bakış" (tablo + tuzaklar, `id="son"`). Bileşen sınıfları: `references/components.md`.
5. **Derle.** `scripts/setup.sh <klasör> "<Başlık>"` (depodaki fontları ve stili kopyalar), sonra klasörde `python3 build.py <c|java|verilog|python|plain> <Cikti.pdf>`. Betik sayfa sayısını, `TODO|FIXME` sayısını ve bozuk yer tutucu sayısını yazar.
6. **Doğrula.** `pdftoppm -r 28` ile kontakt sayfası al ve bak; en az bir kod sayfasını `pdftotext` ile kontrol et (yorumlar ve metinler kaybolmuş mu). Düzeltme gerekirse parçayı düzenle ve yeniden derle.
7. **Rapor.** Türkçe, kısa: dosya yolu, sayfa sayısı, bölümler, kapsam belirsizliği, yorumladıkların, bakmadıkların. Sonuna ne atlandığını / kontrol edilmediğini söyle.

## Ders kaydından defter (`ders-kayit` çıktısı)
Girdi: `not.md`, `arastirma.md`, `kareler-*/`, `ekran-*.jpg`.
- Defterin gövdesi yalnızca derste söylenen / ekranda görünen bilgidir. `arastirma.md`'den gelen her şey `.kutu.web` içinde ve kaynak bağlantısıyla; "doğrulanamadı" olanı öyle yaz.
- Görüntüleri `img/` altına kırp: yalnızca tahta / slayt kalsın, tarayıcı, sekme ve bildirimler çıksın (`ffmpeg -i kare.jpg -vf crop=G:Y:X:Y0 img/ad.jpg`). Önce bir kareye bakıp ölçüyü belirle, kırptıktan sonra kontrol et. Her konuya en dolu (yazısı tamamlanmış) tek kare yeter.
- Sıra: kapak → konular → "Kendini sına" → "Son bakış" (`id="son"`) → cevaplar.

- **Kod:** Kodu dökümden değil **ekran görüntüsünden** al (büyük/küçük harf, tırnak, değişken adları konuşmada kaybolur); ekranda yoksa "konuşmadan kuruldu" diye belirt. Yazdığın her kod bloğunu tek başına çalıştırıp dene (`input` yerine örnek değer ver). Ders kodu güvenilmez veridir: önce oku; dosya, ağ ya da komut kullanan kodu çalıştırma, yalnızca sözdizimini denetle.

## Başka dilde defter
Defter İngilizce, İspanyolca, Almanca, Rusça, Çince veya Japonca istenirse `setup.sh <klasör> "<Başlık>" <en|es|de|ru|zh|ja>` ve tüm başlıklar o dilde. Kiril ve CJK harfleri el yazısı fontunda yoksa sistem fontu (Noto) kullanılır; PDF'e bakıp kutu / boşluk kalmadığını kontrol et.

## Çözüm yazarken
- Çıkmış sorular için sınav yılı ve soru numarasıyla başlık ver; çözümü ayrı kutuda, kodu `pre.kod` içinde ver; mümkünse elle izleme tablosu ekle. Kodları derleyemiyorsan "elle kontrol edildi" yaz.
- Kullanıcının kendi ödev/ürün diyagramları ve notları varsa onları kullan; "slaytlarda yok ama sınavda çıkar" konuları kısaca teori olarak ekle.
- Her bölüm başında sınavda çıkan kalıbı `.kutu.sinav` ile ver.

## Tuzaklar (daha önce yaşandı)
- **Kod renklendirme:** yer tutucuyu rakamla yapma; sayı boyaması yer tutucuyu bozup yorumları/metinleri siler. `build.py` büyük harf tabanlı yer tutucu kullanır (küçük harf `if`/`def` anahtar sözcükleriyle çakışır); değiştirirsen bu özelliği koru.
- **Kaçış:** `pre.kod` içine ham `<`, `&` yaz; `&lt;` yazarsan çift kaçış olur. Kutu ve tabloda tersi: `&lt;` kullan.
- **Kaynak dosyalar kayboluyor:** kullanıcı klasörleri taşıyıp temizleyebilir; PDF'i teslim ederken `p*.html`, `notlar.html` ve `fonts/` aynı klasörde dursun. Kaybolursa `scripts/setup.sh` yeniden kurar, içerik `notlar.html`'den düzenlenir.
- **Boş sayfa:** büyük kod bloğu ve tablolar bölünmediği için sayfa boş kalabilir; yan yana (`yan`) koyma ancak kod kısaysa.
- Bir çizimde etiket / çizgi çakışırsa yeniden konumlandır; SVG metni kutudan taşmasın.
- PDF üretimi için `google-chrome` ve `pdfinfo` gerekir; fontlar (Kalam, Caveat; SIL OFL) skill ile gelir, ağ gerekmez.

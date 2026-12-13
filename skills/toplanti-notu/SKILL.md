---
name: toplanti-notu
description: Zoom, Microsoft Teams, Google Meet veya başka bir görüşmeyi (bot sokmadan, bilgisayarın sesinden ve istenirse mikrofondan) kaydeder, yerelde yazıya döker ve kararlar, yapılacaklar (kim, ne, ne zaman) ve açık sorulardan oluşan toplantı notu çıkarır. "toplantıyı not al", "görüşmeyi kaydet", "Zoom / Teams toplantısı", "meeting notes", "record the meeting" dendiğinde kullan. Ders ve eğitim için ders-kayit kullanılır.
---

# Toplantı notu

Betikler `ders-kayit` skill'indedir: `~/.claude/skills/ders-kayit/scripts/`. `install.sh` ikisini birlikte kurar; yalnızca bu klasörü kopyalarsan betikler bulunamaz. İsteğe bağlı bir özelliktir: yalnızca kullanıcı istediğinde kayıt başlat.

## Başlamadan
- **İzin şart:** katılımcılara kaydedildiğini söylemesi gerektiğini her seferinde hatırlat.
- Sor (bilinmiyorsa): toplantının adı, konuşulan dil, notun dili, kendi sesi de kaydedilsin mi, ekran görüntüsü alınsın mı.
- Mikrofon kaydı için **kulaklık** taktır: hoparlörden dinlerse karşı tarafın sesi mikrofona da girer ve satırlar iki kez yazılır.
- Ekran görüntüsü tüm ekranı alır; toplantıda varsayılan olarak `--ekransiz` kullan, paylaşılan sunum gerekiyorsa aç.

## Kayıt ve döküm
1. Varsayılan komut `scripts/kaydet.sh <ad> --ekransiz --dil <kayıt-dili>` (arka planda). Kullanıcı kendi sesinin de kaydedilmesini istediyse `--mikrofon` ekle ve uygulama içi "sessize al" seçeneğinin bu kaydı durdurmadığını söyle. Kullanıcı ekran görüntüsü istediyse `--ekransiz` seçeneğini kaldır.
Konuşmacıları ayırmak için (yalnızca `whisperx` kuruluysa ve `HF_TOKEN` tanımlıysa) komutun önüne `DERS_KAYIT_KONUSMACI=1` ekle; manuel dökümde `--konusmaci`. Token'ı kullanıcıdan isteme, sohbete yazdırma.
2. Kayıt bitince otomatik dökümün tamamlanmasını bekle. Manuel döküm gerekiyorsa `scripts/dok.py ~/dersler/<klasör>/kayit-*.wav --dil <kayıt-dili>` çalıştır. Yanındaki `mikrofon-*.wav` kendiliğinden birleştirilir ve satırlar `BEN:` (mikrofon) ve `KARSI:` (sistem sesi) diye işaretlenir.

## Not (`not.md`, istenen dilde)
- Kullanıcının kendi notu (sohbette yazdığı, dosya ya da fotoğraf) varsa oturum klasörüne `benim-notum*` olarak koy, her maddesini "(kendi notum)" diye nota kat; dökümle çelişirse ikisini de yaz
- Başlık, tarih, süre, 3-5 satır özet
- **Kararlar** (zaman damgalı)
- **Yapılacaklar**: kim, ne, ne zaman; söylenmediyse "belirtilmedi". `BEN:` satırlarından kullanıcının üstlendikleri ayrı listede
- **Açık sorular**
- Konu konu görüşme notları
- Anlaşılmayan ad, sayı, terim

`K1`, `K2`… (veya `KARSI K1:`) ses ayrımıdır, isim değildir; adı dökümden anlaşılırsa eşleştir, anlaşılmazsa "Konuşmacı 1" yaz. Aynı kişi iki etikete bölünebilir.
`KARSI:` tek bir kişi değildir: konuşan adı dökümden veya ekrandan anlaşılmıyorsa uydurma.
`[OLASI YANKI]` işaretli satırları yakındaki `KARSI:` satırlarıyla karşılaştır. Söyleyen kişi belirsizse bunu notta belirt.

## Sonrası (yalnızca istenirse, göndermeden önce göster ve onay al)
Özet e-postası taslağı (Gmail), görevler (ClickUp), takvim. İnternet araştırması yalnızca istenirse ve toplantıdaki kişi, şirket, proje adı sorguya girmeden.

Claude olmadan: `scripts/not.py <klasör> --tur toplanti --dil <dil> --ai codex|gemini|ollama`.

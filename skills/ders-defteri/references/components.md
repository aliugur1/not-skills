# Defter bileşenleri (HTML sınıfları)

Parça dosyalarına (`p1.html`, `p2.html`, ...) yazılır; `build.py` hepsini `head.html` ile birleştirir.

## Sayfa iskeleti
```html
<section class="cover"> <span class="kicker">vize defteri ✎</span> <h1>Ders<br>Adı</h1>
  <p class="sub">alt başlık</p> <ol><li><b>1</b> <a href="#b1">Konu</a> — özet</li>…</ol>
  <svg class="doodle" …/> <p class="kucuk">Kaynaklar + uyarılar</p> </section>

<section class="hafta" id="b1">
  <header class="hh"><span class="no">1</span><div><h1>Başlık</h1><p class="sub">alt başlık</p></div></header>
  <h2>Alt başlık</h2> …
</section>
```
Kısa bölümlerde (yarım sayfadan az) `class="hafta akici"` kullan: yeni sayfa açmaz, sayfalar boş kalmaz.
Rozet 3+ karakterse (`1–2`) `<span class="no" style="font-size:34px">`.

## Kutular
| Sınıf | Ne için |
|---|---|
| `.kutu.tanim` (mavi kesikli) | tanım |
| `.kutu.sinav` (sarı) | sınavda çıkan soru / kalıp / ezber |
| `.kutu.dikkat` (kırmızı) | tuzak, uyarı, kaynak uyarısı |
| `.kutu.puf` (yeşil) | ipucu, not |
Hepsi `<div class="kutu sinav"><span class="bsl">Başlık</span>metin</div>`.

| `.kutu.web` (gri noktalı) | yalnızca internetten gelen bilgi; kaynak bağlantısıyla. "İnternetten ·" yazısını kutu kendisi ekler: `.bsl` içine yalnızca konuyu yaz |

## Ders kaydından gelenler
- `<span class="zaman">[04:11]</span>`: kayıttaki an.
- Ekran görüntüsü: `<figure class="ekran"><img src="img/ad.jpg"><figcaption>açıklama · 01:30</figcaption></figure>`
- Kendini sına: `<ol class="soru"><li>Soru?</li></ol>` (her sorunun altına yazma çizgisi gelir), cevaplar sonda `<div class="cevaplar"><h2>Cevaplar</h2>…</div>`.

## Yerleşim
- `<div class="row2"> <div>…</div><div>…</div> </div>`: iki sütun. 3 kutu da konabilir.
- `<div class="yan"> <div>sol</div><div>sağ</div> </div>`: yan yana (kod + açıklama). Dar sütunda uzun kod satırları kırılır; uzun kodu yan yana koyma.
- `<table style="break-inside:avoid">`: tabloyu sayfa sonunda bölmez. Çok uzun tabloda stili çıkar.
- `<ol class="adim">`: numaralı kırmızı daireli adımlar.
- `<mark>`: sarı vurgu. `<code class="hyp">x</code>`: satır içi kod. `<p class="kucuk">`: küçük not.
- `<div class="blk">`: bölünmeyen blok (SVG için).

## Kod
```html
<pre class="kod" data-t="Başlık (kırmızı el yazısı)">
ham kod: &lt; &amp; yazma, doğrudan < & yaz (build.py kaçışları yapar)
</pre>
```
Sadece `pre.kod` içinde ham karakter yaz; kutular ve tablolarda `&lt; &amp; &gt;` kullan.

## SVG çizim
`<svg class="doodle" width=".." height=".." viewBox="..">`: yazılar Caveat fontu. Renkler: mavi `#2C5F8A`, mercan `#D85C4A`, zeytin `#5C6B4F`, koyu `#27324a`. Ok için `<marker>` tanımla; etiketleri şekille çakıştırma.

## Sayfa kırma
`#son{break-before:page}` hazır (id="son" son bakış bölümü). Büyük `pre.kod` ve tablolar bölünmez; bu yüzden bazı sayfalar boş kalabilir, kabul edilebilir.

# Fizik 1 çalışma notları

Akdeniz Üniversitesi Kimya Bölümü Fizik 1 dersi için kişisel çalışma notları. Bölüm sırası ve kitap soruları
Bekir Karaoğlu, *Üniversiteler İçin Fizik* (Bölüm 1–9) esas alınarak hazırlandı. Hesaplarda kitaptaki gibi
g = 10 m/s² alınmıştır. Hoca onayından geçmemiştir.

## Üniteler

1. Birimler ve vektörler
2. Doğrusal hareket
3. İki boyutta hareket
4. Newton'un hareket yasaları
5. İş ve enerji
6. İmpuls, momentum ve kütle merkezi
7. Katı cisimlerin dönme hareketi
8. Statik denge
9. Harmonik hareket

Her ünitede konu anlatımı, çözümlü örnekler, "Kendini dene" soruları, kitabın bölüm sonu testi ve
problemlerinin çözümleri, formül özeti var.

## Yapı

- `icerik/*.txt`: ünite metinleri (basit işaretleme dili)
- `cizim.py`: formülden hesaplanan SVG çizimler
- `build.py`: `icerik/` içeriğini `site/` altına statik HTML olarak derler
- `statik/`: stil ve betik dosyaları
- `site/`: derlenmiş site (ders sayfaları ve yazdırılabilir sürümler)

## Derleme ve önizleme

Ek bir kütüphane gerekmez, yalnızca Python 3:

```
py build.py
cd site
py -m http.server 8000
```

Sonra tarayıcıda http://localhost:8000 adresini açın. Yazdırmak için her ünitenin "Yazdır" sayfasını kullanın.

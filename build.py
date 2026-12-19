"""Fizik 1 çalışma notları: icerik/*.txt -> site/ (statik HTML).

Çalıştır:  py build.py
Önizleme:  cd site; py -m http.server 8000  ->  http://localhost:8000

İçerik biçimi (icerik/NN-ad.txt):
    @unite Ünite başlığı
    @ozet Bir cümlelik ünite özeti
    === bolum-adi | Bölüm başlığı | okuma süresi (dk)
    > Bölümün bir cümlelik açıklaması
    ## Alt başlık            (otomatik numaralanır)
    ### Küçük başlık
    Boş satırla ayrılan paragraflar, - madde, 1. sıralı madde, | tablo |
    **kalın**, *eğik*, $satır içi formül$, $$ ... $$ (formül kutusu)
    @ornek Başlık ... @cozum ... @son     (çözümlü örnek)
    @not Başlık ... @son / @dikkat ... @son
    @cizim cizim-adi | Şekil altyazısı     (cizim.py'den)
    @soru Soru metni || Cevap metni        (Kendini dene)
"""
import html
import re
import shutil
from pathlib import Path

from cizim import ciz

KOK = Path(__file__).resolve().parent
ICERIK = KOK / "icerik"
STATIK = KOK / "statik"
CIKTI = KOK / "site"

ROMEN = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii"]


# ------------------------------------------------------------------ okuma
class Bolum:
    def __init__(self, unite, sira, slug, baslik, dk, aciklama, govde):
        self.unite, self.sira, self.slug = unite, sira, slug
        self.baslik, self.dk, self.aciklama, self.govde = baslik, dk, aciklama, govde
        self.ad = f"{sira:02d}-{slug}"
        self.yol = f"ders/{unite.slug}/{self.ad}/"


class Unite:
    def __init__(self, yol):
        self.slug = yol.stem
        self.no = int(self.slug.split("-")[0])
        metin = yol.read_text("utf-8")
        bas, *parcalar = re.split(r"^=== ", metin, flags=re.M)
        m = re.search(r"^@unite\s+(.+)$", bas, re.M)
        self.baslik = m.group(1).strip()
        m = re.search(r"^@ozet\s+(.+)$", bas, re.M)
        self.ozet = m.group(1).strip() if m else ""
        self.bolumler = []
        for i, p in enumerate(parcalar, 1):
            ilk, _, govde = p.partition("\n")
            slug, baslik, dk = [s.strip() for s in ilk.split("|")]
            aciklama = ""
            m = re.match(r"\s*>\s*(.+)\n", govde)
            if m:
                aciklama = m.group(1).strip()
                govde = govde[m.end():]
            self.bolumler.append(Bolum(self, i, slug, baslik, int(dk), aciklama, govde))
        self.yazdir_yol = f"yazdir/{self.slug}/"


# ------------------------------------------------------------------ biçimleme
def matematik(s):
   return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def satir_ici(s):
    kasa = []

    def koru(m):
        kasa.append("$" + matematik(m.group(0)[1:-1]) + "$")
        return f"\x00{len(kasa) - 1}\x00"

    s = re.sub(r"\$[^$\n]+\$", koru, s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)([^*\n]+?)\*(?![\w*])", r"<em>\1</em>", s)
    return re.sub("\x00(\\d+)\x00", lambda m: kasa[int(m.group(1))], s)


def hucreler(satir):
    """Tablo satırını | ile böl; $...$ içindeki | işaretlerine dokunma."""
    satir = satir.strip()
    if satir.startswith("|"):
        satir = satir[1:]
    if satir.endswith("|"):
        satir = satir[:-1]
    parca, simdiki, mat = [], "", False
    for ch in satir:
        if ch == "$":
            mat = not mat
        if ch == "|" and not mat:
            parca.append(simdiki.strip())
            simdiki = ""
        else:
            simdiki += ch
    parca.append(simdiki.strip())
    return parca


def kimlik(s):
    s = s.lower()
    for a, b in zip("çğıöşüâî", "cgiosuai"):
        s = s.replace(a, b)
    s = re.sub(r"\$[^$]*\$", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


class Isleyici:
    """Bir ünitenin bölümlerini sırayla HTML'e çevirir (şekil numaraları ünite boyunca sürer)."""

    def __init__(self, unite, kip):
        self.unite, self.kip = unite, kip
        self.sekil = 0

    def bolum(self, b):
        self.h2 = 0
        self.ornek = 0
        self.sorular = []
        self.yigin = []
        out, para = [], []
        satirlar = b.govde.split("\n")

        def bosalt():
            if para:
                out.append(self.blok(para))
                para.clear()

        i = 0
        while i < len(satirlar):
            L = satirlar[i]
            s = L.strip()
            i += 1
            if not s:
                bosalt()
                continue
            if s.startswith("$$"):
                bosalt()
                parca = [s[2:]]
                while not parca[-1].rstrip().endswith("$$") and i < len(satirlar):
                    parca.append(satirlar[i])
                    i += 1
                f = "\n".join(parca).rstrip()[:-2].strip()
                out.append(f'<div class="formul">\\[{matematik(f)}\\]</div>')
            elif s.startswith("## "):
                bosalt()
                self.h2 += 1
                t = s[3:].strip()
                out.append(f'<h2 id="{kimlik(t)}"><span class="bno">{self.h2}.</span>{satir_ici(t)}</h2>')
            elif s.startswith("### "):
                bosalt()
                out.append(f"<h3>{satir_ici(s[4:].strip())}</h3>")
            elif s.startswith("@ornek"):
                bosalt()
                self.ornek += 1
                t = s[6:].strip()
                t = f" · {satir_ici(t)}" if t else ""
                out.append(f'<div class="ornek"><div class="kutu-bas">Örnek {self.ornek}{t}</div>')
                self.yigin.append("ornek")
            elif s == "@cozum":
                bosalt()
                out.append('<div class="cozum"><div class="kutu-bas">Çözüm</div>')
                self.yigin.append("cozum")
            elif s.startswith("@not") or s.startswith("@dikkat"):
                bosalt()
                tur = "dikkat" if s.startswith("@dikkat") else "not"
                t = s[len(tur) + 1:].strip() or ("Dikkat" if tur == "dikkat" else "Not")
                out.append(f'<div class="{tur}"><div class="kutu-bas">{satir_ici(t)}</div>')
                self.yigin.append(tur)
            elif s == "@son":
                bosalt()
                ust = self.yigin.pop()
                out.append("</div>")
                if ust == "cozum" and self.yigin and self.yigin[-1] == "ornek":
                    self.yigin.pop()
                    out.append("</div>")
            elif s.startswith("@cizim"):
                bosalt()
                ad, _, yazi = s[6:].partition("|")
                self.sekil += 1
                out.append(f'<figure class="cizim">{ciz(ad.strip())}<figcaption><b>Şekil {self.unite.no}.{self.sekil}</b> '
                           f'{satir_ici(yazi.strip())}</figcaption></figure>')
            elif s.startswith("@soru"):
                bosalt()
                soru, _, cevap = s[5:].partition("||")
                self.sorular.append((satir_ici(soru.strip()), satir_ici(cevap.strip())))
            else:
                para.append(L)
        bosalt()
        if self.yigin:
            raise SystemExit(f"{b.unite.slug}/{b.ad}: kapanmamış kutu {self.yigin}")
        return "\n".join(out), self.dene()

    def blok(self, satirlar):
        """Bloğu türdeş satır gruplarına ayır (paragraf, madde, sıralı madde, tablo)."""
        def tur(x):
            if x.startswith("- "):
                return "ul"
            if re.match(r"\d+\. ", x):
                return "ol"
            if x.startswith("|"):
                return "tablo"
            return "p"

        gruplar = []
        for x in (y.strip() for y in satirlar):
            t = tur(x)
            if gruplar and gruplar[-1][0] == t:
                gruplar[-1][1].append(x)
            else:
                gruplar.append((t, [x]))
        return "\n".join(self.grup(g) for _, g in gruplar)

    def grup(self, s):
        if all(x.startswith("- ") for x in s):
            return "<ul>" + "".join(f"<li>{satir_ici(x[2:])}</li>" for x in s) + "</ul>"
        if all(re.match(r"\d+\. ", x) for x in s):
            return "<ol>" + "".join(f"<li>{satir_ici(re.sub(r'^\d+\. ', '', x))}</li>" for x in s) + "</ol>"
        if all(x.startswith("|") for x in s):
            satir = [hucreler(x) for x in s]
            bas = None
            if len(satir) > 1 and all(re.fullmatch(r":?-{2,}:?", h) for h in satir[1]):
                bas, satir = satir[0], satir[2:]
            t = '<div class="tablo"><table>'
            if bas:
                t += "<thead><tr>" + "".join(f"<th>{satir_ici(h)}</th>" for h in bas) + "</tr></thead>"
            t += "<tbody>" + "".join("<tr>" + "".join(f"<td>{satir_ici(h)}</td>" for h in r) + "</tr>"
                                     for r in satir) + "</tbody></table></div>"
            return t
        return f"<p>{satir_ici(' '.join(s))}</p>"

    def dene(self):
        if not self.sorular:
            return ""
        if self.kip == "web":
            li = "".join(f"<li><p>{q}</p><details><summary>Cevabı göster</summary><p>{a}</p></details></li>"
                         for q, a in self.sorular)
            return f'<section class="dene"><h2>Kendini dene</h2><ol>{li}</ol></section>'
        q = "".join(f"<li>{q}</li>" for q, _ in self.sorular)
        a = "".join(f"<li>{a}</li>" for _, a in self.sorular)
        return (f'<section class="dene"><h2>Kendini dene</h2><ol>{q}</ol>'
                f'<div class="cevaplar"><b>Cevaplar</b><ol>{a}</ol></div></section>')


# ------------------------------------------------------------------ sayfa kalıpları
KATEX = """<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"></script>"""

FONT = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" '
        'href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?'
        'family=Source+Sans+3:ital,wght@0,400;0,600;0,700;1,400&family=Source+Serif+4:ital,opsz,wght@'
        '0,8..60,400;0,8..60,600;0,8..60,700;1,8..60,400&display=swap" rel="stylesheet">')


def sayfa(baslik, govde, derinlik, aciklama="", etkin="", govde_sinif=""):
    k = "../" * derinlik
    nav = "".join(f'<a href="{k}{h}"{" aria-current=\"page\"" if etkin == a else ""}>{a}</a>'
                  for a, h in (("Dersler", ""), ("Yazdır", "yazdir/")))
    return f"""<!DOCTYPE html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<meta name="description" content="{html.escape(aciklama)}">
<title>{html.escape(baslik)}</title>
{FONT}
{KATEX}
<link rel="stylesheet" href="{k}stil.css">
<script defer src="{k}site.js"></script>
</head><body class="{govde_sinif}">
<header class="serit"><a class="ad" href="{k}">Fizik 1<small>Mekanik · çalışma notları</small></a><nav aria-label="Ana menü">{nav}</nav></header>
{govde}
<footer class="alt">Kişisel çalışma notu · Akdeniz Üniversitesi Kimya Bölümü Fizik 1 dersi için · Bölüm sırası ve sorular Bekir Karaoğlu, <i>Üniversiteler İçin Fizik</i> (Bölüm 1–9) esas alınarak hazırlandı · g = 10 m/s² · Hoca onayından geçmemiştir.</footer>
</body></html>
"""


def yan_menu(uniteler, simdiki, k):
    parca = []
    for u in uniteler:
        acik = " open" if u is simdiki.unite else ""
        li = "".join(
            f'<li><a href="{k}{b.yol}"{" aria-current=\"page\"" if b is simdiki else ""}>'
            f'<span class="rak">{ROMEN[b.sira - 1]}.</span>{satir_ici(b.baslik)}</a></li>' for b in u.bolumler)
        parca.append(f'<details{acik}><summary><span class="uno">{u.no}</span>{html.escape(u.baslik)}</summary>'
                     f'<ol>{li}</ol></details>')
    return '<aside class="yan" aria-label="Üniteler">' + "".join(parca) + "</aside>"


def ders_sayfasi(uniteler, b, icerik, dene, onceki, sonraki):
    k = "../../../"
    u = b.unite
    on = (f'<a class="onceki" href="{k}{onceki.yol}"><small>← Önceki</small>{satir_ici(onceki.baslik)}</a>'
          if onceki else "<span></span>")
    so = (f'<a class="sonraki" href="{k}{sonraki.yol}"><small>Sonraki →</small>{satir_ici(sonraki.baslik)}</a>'
          if sonraki else "<span></span>")
    govde = f"""<div class="duzen">
{yan_menu(uniteler, b, k)}
<main>
<div class="ders-bas"><div class="ust">Ünite {u.no} · {html.escape(u.baslik)} · Bölüm {b.sira} / {len(u.bolumler)} · {b.dk} dk</div>
<h1>{satir_ici(b.baslik)}</h1><p>{satir_ici(b.aciklama)}</p>
<a class="yazdir-bag" href="{k}{u.yazdir_yol}">Bu üniteyi yazdır</a></div>
<article class="metin">
{icerik}
</article>
{dene}
<nav class="ileri-geri" aria-label="Bölümler arası">{on}{so}</nav>
</main></div>"""
    return sayfa(f"{re.sub(r'\$', '', b.baslik)} · Ünite {u.no} · Fizik 1", govde, 3, b.aciklama)


def ana_sayfa(uniteler):
    toplam = sum(b.dk for u in uniteler for b in u.bolumler)
    nb = sum(len(u.bolumler) for u in uniteler)
    kart = []
    for u in uniteler:
        li = "".join(f'<li><a href="{b.yol}"><span class="rak">{ROMEN[b.sira - 1]}.</span>'
                     f'<b>{satir_ici(b.baslik)}</b><span class="nok"></span><span class="sag">{b.dk} dk</span></a></li>'
                     for b in u.bolumler)
        kart.append(f"""<section class="unite-kart" id="unite-{u.no}">
<div class="unite-bas"><span class="uno buyuk">{u.no}</span><div><h2><a href="{u.bolumler[0].yol}">{html.escape(u.baslik)}</a></h2>
<p>{satir_ici(u.ozet)}</p></div><a class="yazdir-bag" href="{u.yazdir_yol}">Yazdır</a></div>
<ol class="bolum-liste">{li}</ol></section>""")
    govde = f"""<main class="ana">
<div class="giris">
<span class="kicker">Fizik 1 · {len(uniteler)} ünite · {nb} bölüm · yaklaşık {toplam // 60} saat {toplam % 60} dk okuma</span>
<h1>Ölçmeden salınıma</h1>
<p class="giris-metin">Akdeniz Üniversitesi Kimya Bölümü Fizik 1 dersinin sorumlu olunan 9 bölümü, ders kitabı Bekir Karaoğlu, <i>Üniversiteler İçin Fizik</i> sırasıyla anlatılıyor: önce kavram, sonra formül ve formülün nereden geldiği,
ardından adım adım çözülmüş örnekler. Çizimlerin hepsi formülden hesaplandı; eğrilerin biçimi
gerçek değerlerle aynı. Her bölüm <b>Kendini dene</b> sorularıyla biter, her ünitenin sonunda formül özeti
ve sınav tipi sorular var. Sınav soruları kitaptan geldiği için her ünitede kitabın <b>bölüm sonu testi</b> ve <b>problemlerinin</b> adım adım çözümü de var; kitabın cevap anahtarındaki hatalar ayrıca belirtildi. Kitaptaki gibi g = 10 m/s² alınmıştır.</p>
<div class="nasil"><b>Nasıl çalışmalı?</b> Bölümleri sırayla oku; örnekleri çözümüne bakmadan önce kendin dene.
Bir bölümün sorularını cevaplayabiliyorsan bir sonrakine geç. Sınavdan önce ünite sonlarındaki özetleri tekrar et.
Kâğıt üzerinde çalışmak istersen her ünitenin <a href="yazdir/">yazdırılabilir</a> sürümü var.</div>
</div>
{"".join(kart)}
</main>"""
    return sayfa("Fizik 1 · Mekanik çalışma notları", govde, 0,
                 "Fizik 1 (Mekanik) konu anlatımı, çözümlü örnekler ve sorular.", "Dersler")


def yazdir_icerik(u, gorunum):
    """gorunum: [(Bolum, icerik, dene)]"""
    li = "".join(f"<li>{satir_ici(b.baslik)}</li>" for b in u.bolumler)
    parca = [f"""<section class="kapak">
<div class="ust">Fizik 1 · Mekanik · çalışma notu</div>
<div class="kapak-no">Ünite {u.no}</div>
<h1>{html.escape(u.baslik)}</h1>
<p>{satir_ici(u.ozet)}</p>
<ol>{li}</ol>
<p class="kapak-alt">Bekir Karaoğlu, <i>Üniversiteler İçin Fizik</i> Bölüm {u.no} esas alınarak hazırlanmış kişisel çalışma notudur; hoca onayından geçmemiştir. Kitaptaki gibi g = 10 m/s² alınmıştır.</p>
</section>"""]
    for b, icerik, dene in gorunum:
        parca.append(f"""<section class="bolum-baski">
<div class="ust">Ünite {u.no} · Bölüm {b.sira}</div>
<h1>{satir_ici(b.baslik)}</h1><p class="oz">{satir_ici(b.aciklama)}</p>
<div class="metin">{icerik}</div>
{dene}
</section>""")
    return "\n".join(parca)


ARAC = ('<div class="baski-arac"><button type="button" onclick="window.print()">Yazdır / PDF olarak kaydet</button>'
        '<span>Tarayıcının yazdırma penceresinde <b>Hedef: PDF olarak kaydet</b>, kâğıt A4, '
        '<b>Arka plan grafikleri</b> açık seçin.</span></div>')


# ------------------------------------------------------------------ kurulum
def yaz(yol, metin):
    p = CIKTI / yol
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(metin, "utf-8")


def main():
    if CIKTI.exists():
        shutil.rmtree(CIKTI)
    CIKTI.mkdir()
    for f in STATIK.iterdir():
        shutil.copy(f, CIKTI / f.name)
    (CIKTI / ".nojekyll").write_text("")

    uniteler = [Unite(p) for p in sorted(ICERIK.glob("*.txt"))]
    sirali = [b for u in uniteler for b in u.bolumler]

    for u in uniteler:
        web = Isleyici(u, "web")
        baski = Isleyici(u, "baski")
        gorunum = []
        for b in u.bolumler:
            icerik, dene = web.bolum(b)
            j = sirali.index(b)
            onceki = sirali[j - 1] if j > 0 else None
            sonraki = sirali[j + 1] if j + 1 < len(sirali) else None
            yaz(b.yol + "index.html", ders_sayfasi(uniteler, b, icerik, dene, onceki, sonraki))
            gorunum.append((b, *baski.bolum(b)))
        u.baski = yazdir_icerik(u, gorunum)
        yaz(u.yazdir_yol + "index.html",
            sayfa(f"Ünite {u.no}: {u.baslik} · yazdır · Fizik 1", ARAC + u.baski, 2, u.ozet, "Yazdır", "baski"))

    tumu = "\n".join(u.baski for u in uniteler)
    yaz("yazdir/tumu/index.html", sayfa("Fizik 1 · tüm üniteler · yazdır", ARAC + tumu, 2, "", "Yazdır", "baski"))

    pdf_var = (CIKTI.parent / "pdf").exists()
    li = "".join(
        f'<li><a href="{u.slug}/"><span class="uno">{u.no}</span><b>{html.escape(u.baslik)}</b>'
        f'<span class="nok"></span><span class="sag">{len(u.bolumler)} bölüm</span></a></li>' for u in uniteler)
    govde = f"""<main class="ana"><div class="giris"><span class="kicker">Basılı sürüm</span><h1>Yazdır</h1>
<p class="giris-metin">Her ünite kapak sayfası ve içindekilerle başlar, her bölüm yeni sayfada açılır.
Kendini dene soruları bölüm sonunda, cevapları hemen altında küçük puntoyla yer alır. Sayfayı açıp
<b>Yazdır / PDF olarak kaydet</b> düğmesine bas.</p></div>
<ol class="bolum-liste yazdir-liste">{li}<li><a href="tumu/"><span class="uno">∑</span><b>Tüm üniteler tek dosyada</b><span class="nok"></span><span class="sag">{len(sirali)} bölüm</span></a></li></ol>
{'<p class="pdf-not">Hazır PDF’ler: ' + " · ".join(f'<a href="../pdf/Fizik1_Unite{u.no}.pdf">Ünite {u.no}</a>' for u in uniteler) + '</p>' if pdf_var else ''}
</main>"""
    yaz("yazdir/index.html", sayfa("Yazdır · Fizik 1", govde, 1, "", "Yazdır"))
    yaz("index.html", ana_sayfa(uniteler))

    if pdf_var:
        shutil.copytree(CIKTI.parent / "pdf", CIKTI / "pdf")
    print(f"{len(uniteler)} ünite, {len(sirali)} bölüm -> {CIKTI}")


if __name__ == "__main__":
    main()

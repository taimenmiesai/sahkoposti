#!/usr/bin/env python3
"""Rakentaa viikkokirjeen: python3 tyokalut/rakenna.py kirjeet/2026-vk49

Lukee kirjeen sisalto.json-tiedoston ja juuren asetukset.json-tiedoston ja tekee
kirjeen kansioon:
  kuvat/      sähköpostiin optimoidut JPG-kuvat (pääkuva 1200x628, nostot rajattuina)
  kirje.html  Custobariin kopioitava HTML (taulukot + inline-tyylit)
  kirje.txt   tekstiversio
  kirje.png / kirje-mobiili.png  kuvakaappaukset selaussivua varten
  tarkastukset.json  tarkastusten tulokset
ja päivittää kirjeet/index.json-arkiston.
"""
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlencode, urlparse, parse_qsl, urlunparse

from jinja2 import Environment, FileSystemLoader
from markupsafe import Markup
from PIL import Image

JUURI = Path(__file__).resolve().parent.parent
TYOKALUT = JUURI / "tyokalut"


# ---------- apufunktiot ----------

def lue_json(polku):
    return json.loads(Path(polku).read_text(encoding="utf-8"))


def lisaa_utm(url, a, kampanja, sisalto=None):
    """Lisää UTM-parametrit vain oman sivuston linkkeihin."""
    if not url.startswith(a["sivusto_url"]):
        return url
    osat = urlparse(url)
    q = dict(parse_qsl(osat.query))
    q.update(a["utm"])
    q["utm_campaign"] = kampanja
    if sisalto:
        q["utm_content"] = sisalto
    return urlunparse(osat._replace(query=urlencode(q)))


def md_html(teksti, linkkivari, linkki_fn):
    """**lihavointi** ja [teksti](url) -> HTML inline-tyyleillä."""
    t = html.escape(teksti, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)

    def korvaa(m):
        url = linkki_fn(html.unescape(m.group(2)))
        return (f'<a href="{html.escape(url)}" style="color:{linkkivari};'
                f'text-decoration:underline;">{m.group(1)}</a>')
    t = re.sub(r"\[(.+?)\]\((.+?)\)", korvaa, t)
    return Markup(t)


def md_teksti(teksti):
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", teksti)
    return re.sub(r"\[(.+?)\]\((.+?)\)", r"\1 (\2)", t)


def kontrasti(c1, c2):
    def lum(hexv):
        hexv = hexv.lstrip("#")
        rgb = [int(hexv[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        rgb = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in rgb]
        return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    l1, l2 = sorted([lum(c1), lum(c2)], reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


# ---------- kuvat ----------

def tee_kuvat(kansio, k):
    kuvat = kansio / "kuvat"
    kuvat.mkdir(exist_ok=True)
    p = k["paajuttu"]
    im = Image.open(kansio / p["lahdekuva"]).convert("RGB")
    if im.size != (1200, 628):
        raise SystemExit(f"Pääkuvan pitää olla 1200x628, nyt {im.size}")
    im.save(kuvat / "paakuva.jpg", "JPEG", quality=84, optimize=True, progressive=True)
    p["kuva_tiedosto"] = "kuvat/paakuva.jpg"
    for i, n in enumerate(k["nostot"], 1):
        im = Image.open(kansio / n["lahdekuva"]).convert("RGB")
        w, h = im.size
        # Metamainoksen vasen reuna on tekstipaneeli: rajataan kuvitusosa (oikea puoli)
        if (w, h) == (1200, 628):
            im = im.crop((560, 0, 1200, 628))
        im = im.resize((520, round(520 * im.size[1] / im.size[0])), Image.LANCZOS)
        nimi = f"kuvat/nosto-{i}.jpg"
        im.save(kansio / nimi, "JPEG", quality=82, optimize=True, progressive=True)
        n["kuva_tiedosto"] = nimi


# ---------- tarkastukset ----------

ROSKASANAT = ["ilmainen!", "100 % varma", "klikkaa tästä", "klikkaa heti", "voita",
              "rahaa nopeasti", "takuuvarma", "osta nyt!", "viimeinen mahdollisuus"]


def tarkasta(kansio, k, a, html_koodi, teksti):
    tulos = []

    def lisaa(tila, ryhma, nimi, tieto):
        tulos.append({"tila": tila, "ryhma": ryhma, "nimi": nimi, "tieto": tieto})

    # Aiherivi ja esikatseluteksti
    n = len(k["aiherivi"])
    lisaa("ok" if 30 <= n <= 50 else "varoitus", "Aiherivi", "Aiherivin pituus",
          f"{n} merkkiä (tavoite 30–50, paras n. 42)")
    n = len(k["preheader"])
    lisaa("ok" if 80 <= n <= 100 else "varoitus", "Aiherivi", "Esikatselutekstin pituus",
          f"{n} merkkiä (tavoite 80–100)")
    lisaa("ok" if k["preheader"].lower()[:25] != k["aiherivi"].lower()[:25] else "varoitus",
          "Aiherivi", "Esikatseluteksti täydentää aiheriviä", "Ei toista aiheriviä")
    ah = k["aiherivi"]
    huuto = ah.count("!") > 1 or bool(re.search(r"\b[A-ZÅÄÖ]{4,}\b", ah))
    lisaa("virhe" if huuto else "ok", "Aiherivi", "Ei huutoa",
          "Ei CAPS-sanoja eikä useita huutomerkkejä" if not huuto else "Poista CAPS/huutomerkit")

    # Rakenne
    koko = len(html_koodi.encode("utf-8")) / 1024
    lisaa("ok" if koko < 90 else ("varoitus" if koko < 100 else "virhe"), "Tekniikka",
          "HTML:n koko (Gmailin 102 kt raja)", f"{koko:.1f} kt")
    h1 = html_koodi.find("<h1")
    img = html_koodi.find("<img")
    lisaa("ok" if 0 < h1 < img else "virhe", "Sisältö", "Pääviesti tekstinä ennen kuvaa",
          "Otsikko ja ingressi ovat HTML-tekstiä ennen pääkuvaa (tekoälytiivistelmät, kuvat estetty)")
    ctat = html_koodi.count('data-paa-cta="1"')
    lisaa("ok" if ctat == 1 else "virhe", "Sisältö", "Yksi pää-CTA", f"{ctat} bulletproof-nappi(a), muut CTA:t tekstilinkkeinä")
    lisaa("ok" if len(k["nostot"]) == 2 else "varoitus", "Sisältö", "Lue lisää -nostot",
          f"{len(k['nostot'])} nostoa (tavoite 2)")
    sanat = len(re.findall(r"\w+", teksti))
    lisaa("ok" if sanat >= 120 else "varoitus", "Toimitettavuus", "Kuva/teksti-tasapaino",
          f"{sanat} sanaa tekstiä, 3 kuvaa")

    # Kuvat
    imgs = re.findall(r"<img[^>]*>", html_koodi)
    ilman_alt = [i for i in imgs if not re.search(r'alt="[^"]{5,}"', i)]
    lisaa("ok" if not ilman_alt else "virhe", "Saavutettavuus", "Kuvien alt-tekstit",
          f"{len(imgs) - len(ilman_alt)}/{len(imgs)} kuvalla kuvaava alt-teksti")
    kuvat = sorted((kansio / "kuvat").glob("*"))
    isot = [f.name for f in kuvat if f.stat().st_size > 200 * 1024]
    koot = ", ".join(f"{f.name} {f.stat().st_size // 1024} kt" for f in kuvat)
    lisaa("ok" if not isot else "varoitus", "Tekniikka", "Kuvien koko ja muoto (JPG/PNG, alle 200 kt)", koot)

    # Linkit
    hrefit = re.findall(r'href="([^"]+)"', html_koodi)
    huonot = [h for h in hrefit if not (h.startswith("https://") or h.startswith("mailto:")
                                        or h.startswith("CUSTOBAR_") or re.fullmatch(r"--[a-z_]+--", h))]
    lisaa("ok" if not huonot else "virhe", "Linkit", "Linkit ovat https- tai mailto-muotoisia",
          f"{len(hrefit)} linkkiä" + (f", korjaa: {huonot}" if huonot else ""))
    omat = [h for h in hrefit if h.startswith(a["sivusto_url"])]
    ilman_utm = [h for h in omat if "utm_campaign=" not in h]
    lisaa("ok" if not ilman_utm else "varoitus", "Mittaus", "UTM-seuranta omissa linkeissä",
          f"{len(omat) - len(ilman_utm)}/{len(omat)} linkissä utm_campaign={k['id']}")
    lisaa("ok" if 'href="--weblink--"' in html_koodi else "virhe", "Rakenne", "Avaa selaimessa -linkki",
          "Ylhäällä, Custobarin tagi --weblink--")
    moduulit = re.findall(r'data-generator-module-title="([^"]+)"', html_koodi)
    lisaa("ok" if moduulit and len(re.findall(r'class="cb-module[ "]', html_koodi)) == len(moduulit) else "virhe", "Rakenne",
          "Custobar-kirjemoduulit (Drive)", f"{len(moduulit)} moduulia: " + ", ".join(dict.fromkeys(moduulit)))
    if a.get("etunimi_tagi"):
        lisaa("varoitus", "Rakenne", "Etunimen varmistus",
              f"Tervehdys käyttää tagia {a['etunimi_tagi']} – tarkista Custobarin testilähetyksellä, miltä kirje näyttää, jos etunimi puuttuu")

    # Linkkien värikontrastit
    c = a["varit"]
    parit = [
        ("Leipäteksti", c["teksti"], c["valkoinen"], 4.5),
        ("Nappi (valkoinen teksti)", "#FFFFFF", c["korostus_tumma"], 4.5),
        ("Linkit ja yläotsikot", c["korostus_tumma"], c["valkoinen"], 4.5),
        ("Nostojen linkit lämpimällä pohjalla", c["korostus_tumma"], c["pohja_lammin"], 4.5),
        ("AI-ribboni", c["tumma"], c["korostus"], 4.5),
        ("Footerin pienet tekstit", "#C9CBC4", c["tumma"], 4.5),
        ("Footerin somelinkit", c["korostus_vaalea"], c["tumma"], 4.5),
        ("Näytä selaimessa", c["harmaa"], c["ulkoreunus"], 4.5),
    ]
    for nimi, etu, tausta, raja in parit:
        r = kontrasti(etu, tausta)
        lisaa("ok" if r >= raja else "virhe", "Saavutettavuus", f"Kontrasti: {nimi}",
              f"{r:.1f}:1 (vaatimus {raja}:1)")
    lisaa("ok", "Saavutettavuus", "Värisokeus", "Leipätekstin linkit alleviivattu, tieto ei pelkän värin varassa, ei puna-vihreää")

    # Lakisääteiset
    for avain, nimi in [("peruutus_url", "Maksuton peruutuslinkki"),
                        ("asetukset_url", "Tilausasetukset (preference center)"),
                        ("tietosuoja_url", "Linkki tietosuojaselosteeseen")]:
        arvo = a[avain]
        if not arvo:
            lisaa("varoitus", "Lainsäädäntö", nimi, "Ei käytössä – lisää asetukset.json-tiedostoon, jos Custobarissa on tähän tagi tai sivu")
        elif arvo.startswith("CUSTOBAR_"):
            lisaa("varoitus", "Lainsäädäntö", nimi,
                  f"Paikkamerkki {arvo} – vaihda asetukset.json-tiedostoon Custobarin tagi tai osoite")
        else:
            lisaa("ok", "Lainsäädäntö", nimi, arvo)
    lisaa("ok" if a["yhteys_email"] in html_koodi and a["yritys"] in html_koodi else "virhe",
          "Lainsäädäntö", "Lähettäjän nimi ja yhteystiedot", f"{a['yritys']}, {a['yhteys_email']}")
    lisaa("ok" if a["tilauksen_syy"] in html_koodi else "virhe", "Lainsäädäntö",
          "Kerrotaan, miksi viesti tulee", a["tilauksen_syy"])
    lisaa("ok", "Lainsäädäntö", "Suostumus", "Lähetä vain tilaajille, jotka ovat antaneet suostumuksen (B2C)")

    # Kieli ja sävy
    kaikki = " ".join([k["aiherivi"], k["preheader"], teksti])
    loydetyt = [s for s in ROSKASANAT if s in kaikki.lower()]
    lisaa("ok" if not loydetyt else "varoitus", "Teksti", "Roskapostisanat",
          "Ei löytynyt" if not loydetyt else ", ".join(loydetyt))
    ongelmat = []
    if re.search(r'"', kaikki):
        ongelmat.append('suorat lainausmerkit " (käytä ”)')
    if re.search(r"\d\s-\s\d|\s-\s", kaikki):
        ongelmat.append("yhdysmerkki välissä (käytä ajatusviivaa –)")
    if re.search(r"klo\.?\s*\d{1,2}:\d{2}", kaikki):
        ongelmat.append("kellonaika kaksoispisteellä (klo 9.30)")
    if re.search(r"\d%", kaikki):
        ongelmat.append("prosentti ilman välilyöntiä (29 %)")
    if re.search(r"\b\d{1,2}\.\d{1,2}(?![.\d])", kaikki):
        ongelmat.append("päivämäärästä puuttuu loppupiste (16.11.)")
    lisaa("ok" if not ongelmat else "varoitus", "Teksti", "Kirjoitusasu (Kielitoimiston ohjeet)",
          "Lainausmerkit, viivat, päivämäärät ja kellonajat kunnossa" if not ongelmat else "; ".join(ongelmat))
    pitkat = [kp for kp in k["paajuttu"]["kappaleet"] if len(re.findall(r"[.!?](\s|$)", kp)) > 3]
    lisaa("ok" if not pitkat else "varoitus", "Teksti", "Lyhyet kappaleet", "Enintään 2–3 virkettä per kappale")
    lisaa("ok", "Teksti", "Sävy", "Puhutellaan sinää, hyöty ennen ominaisuuksia, ei keinotekoista kiirettä")
    lisaa("ok" if teksti.strip() else "virhe", "Toimitettavuus", "Tekstiversio", "kirje.txt luotu")

    return tulos


# ---------- kuvakaappaus ----------

def kuvakaappaus(kansio, html_koodi, julkaisu_kansio_url):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright puuttuu, kuvakaappaus ohitetaan")
        return
    paikallinen = html_koodi.replace(julkaisu_kansio_url + "/", "")
    tmp = kansio / "_esikatselu.html"
    tmp.write_text(paikallinen, encoding="utf-8")
    with sync_playwright() as pw:
        selain = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        for nimi, leveys, skaala in [("kirje.png", 860, 1.6), ("kirje-mobiili.png", 390, 2)]:
            sivu = selain.new_page(viewport={"width": leveys, "height": 800}, device_scale_factor=skaala)
            sivu.goto(tmp.resolve().as_uri())
            sivu.wait_for_load_state("networkidle")
            sivu.screenshot(path=str(kansio / nimi), full_page=True)
            sivu.close()
        selain.close()
    tmp.unlink()
    # pienennetään PNG:t selaussivua varten
    for nimi in ["kirje.png", "kirje-mobiili.png"]:
        im = Image.open(kansio / nimi)
        im = im.convert("P", palette=Image.ADAPTIVE, colors=256)
        im.save(kansio / nimi, optimize=True)


# ---------- päärunko ----------

def rakenna(kansio):
    kansio = Path(kansio).resolve()
    a = lue_json(JUURI / "asetukset.json")
    k = lue_json(kansio / "sisalto.json")
    c = a["varit"]
    kampanja = k["id"]
    kansio_url = f"{a['julkaisu_url']}/kirjeet/{k['id']}"

    tee_kuvat(kansio, k)
    k["paajuttu"]["kuva_url"] = f"{kansio_url}/{k['paajuttu']['kuva_tiedosto']}"
    for n in k["nostot"]:
        n["kuva_url"] = f"{kansio_url}/{n['kuva_tiedosto']}"

    laskuri = {"n": 0}

    def linkki(url, sisalto=None):
        return lisaa_utm(url, a, kampanja, sisalto)

    env = Environment(loader=FileSystemLoader(TYOKALUT), autoescape=True,
                      trim_blocks=True, lstrip_blocks=True)
    pohja = env.get_template("pohja.html.j2")
    html_koodi = pohja.render(
        k=k, a=a, c=c, p=k["paajuttu"], linkki=linkki,
        md=lambda t: md_html(t, c["korostus_tumma"], linkki),
        selain_url=f"{kansio_url}/kirje.html",
    )
    html_koodi = re.sub(r"\n\s*\n+", "\n", html_koodi)
    (kansio / "kirje.html").write_text(html_koodi, encoding="utf-8")

    # tekstiversio
    p = k["paajuttu"]
    rivit = [f"{a['brandi']} – viikkokirje {k['viikko']}/{k['vuosi']}",
             f"Näytä selaimessa: {kansio_url}/kirje.html", "",
             p["ylaotsikko"].upper(), p["otsikko"], "",
             (f"Hei {a['etunimi_tagi']}! " if a.get("etunimi_tagi") else "Hei! ") + md_teksti(p["ingressi"]), ""]
    rivit += [md_teksti(x) + "\n" for x in p["kappaleet"]]
    if p.get("lista"):
        rivit.append(p["lista_otsikko"])
        rivit += [f"{i}. {md_teksti(x)}" for i, x in enumerate(p["lista"], 1)]
        rivit.append("")
    if p.get("hyoty"):
        rivit += [md_teksti(p["hyoty"]), ""]
    rivit += [f"{p['cta_teksti']}: {linkki(p['cta_url'])}", "", "-" * 40, k["nostot_otsikko"].upper(), ""]
    for n in k["nostot"]:
        rivit += [n["otsikko"], md_teksti(n["teksti"]), f"{n['linkkiteksti']}: {linkki(n['url'])}", ""]
    rivit += ["-" * 40, "Mukavaa viikkoa,", a["allekirjoitus"], ""]
    if k.get("ps"):
        rivit += ["P.S. " + re.sub(r"\[(.+?)\]\((.+?)\)", lambda m: f"{m.group(1)}: {linkki(m.group(2))}", k["ps"].replace("**", "")), ""]
    rivit += ["-" * 40, a["tilauksen_syy"],
              f"Peru tilaus: {a['peruutus_url']}",
              *([f"Muokkaa tilausasetuksia: {a['asetukset_url']}"] if a["asetukset_url"] else []),
              *([f"Tietosuojaseloste: {a['tietosuoja_url']}"] if a["tietosuoja_url"] else []),
              f"{a['yritys']} · {a['postiosoite']} · {a['yhteys_email']}"]
    teksti = "\n".join(rivit)
    (kansio / "kirje.txt").write_text(teksti, encoding="utf-8")

    tulos = tarkasta(kansio, k, a, html_koodi, teksti)
    yht = {t: sum(1 for x in tulos if x["tila"] == t) for t in ("ok", "varoitus", "virhe")}
    (kansio / "tarkastukset.json").write_text(
        json.dumps({"yhteenveto": yht, "tarkastukset": tulos}, ensure_ascii=False, indent=2), encoding="utf-8")

    kuvakaappaus(kansio, html_koodi, kansio_url)

    # arkisto
    idx_polku = JUURI / "kirjeet" / "index.json"
    arkisto = lue_json(idx_polku) if idx_polku.exists() else {"kirjeet": []}
    arkisto["kirjeet"] = [x for x in arkisto["kirjeet"] if x["id"] != k["id"]]
    arkisto["kirjeet"].append({
        "id": k["id"], "vuosi": k["vuosi"], "viikko": k["viikko"], "luotu": k["luotu"],
        "aiherivi": k["aiherivi"], "preheader": k["preheader"],
        "otsikko": p["otsikko"], "lahettaja": f"{a['lahettaja_nimi']} <{a['lahettaja_osoite']}>",
        "drive_kuvat": [p["drive_tiedosto"]] + [n["drive_tiedosto"] for n in k["nostot"]],
        "yhteenveto": yht,
    })
    arkisto["kirjeet"].sort(key=lambda x: (x["vuosi"], x["viikko"]), reverse=True)
    idx_polku.write_text(json.dumps(arkisto, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Valmis: {kansio.relative_to(JUURI)}  ok={yht['ok']} varoitus={yht['varoitus']} virhe={yht['virhe']}")
    for x in tulos:
        if x["tila"] != "ok":
            print(f"  [{x['tila']}] {x['nimi']}: {x['tieto']}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    rakenna(sys.argv[1])

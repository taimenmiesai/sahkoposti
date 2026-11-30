# Viikkoajo: näin uusi kirje tehdään

Ajastettu tehtävä tekee nämä vaiheet joka maanantai. Samat vaiheet voi tehdä myös käsin pyytämällä Claudea: ”Tee tämän viikon LohiAI-kirje”.

## 0. Onko tämän viikon kirje jo tehty?
- Jos kansio `kirjeet/VVVV-vkNN/` (kuluva ISO-viikko) on jo olemassa, älä tee uutta kirjettä äläkä korvaa sitä. Aja vain `python3 tyokalut/rakenna.py` sille, jos pohja on muuttunut, ja raportoi, että viikon kirje on valmiina.

## 1. Valitse pääkuva
- Google Drive → kansio **Metamainonta** (id `1-lb2w2Yt6C6BorRkq0vp896dDee10oi-`).
- Ehdokkaat: kuvat, joiden nimessä on `_facebook-1200x628` (koko 1200×628).
- Ohita kuvat, joiden nimi löytyy `kirjeet/index.json`-tiedoston `drive_kuvat`-listoista pääkuvana (ensimmäinen alkio).
- Valitse uusin jäljelle jäävä. Jos uusia ei ole, älä tee kirjettä vaan kerro siitä.

## 2. Hae aiheen sisältö WordPressistä
- Sivusto `lohiai.wordpress.com`. Aikajana on etusivu (sivu id 6), vaiheet ovat ankkureina `#vaihe-N`.
- Uudet mainoskuvat tekee Metamainonta-simulaattori (repo `taimenmiesai/metamainonta`). Sen `data/series.json` kertoo sarjan id:n (= tiedostonimen alku), ydinviestin ja lähteen (`source.url`, `source.section`). Käytä sitä, kun sarja löytyy sieltä.
- Muuten tunnista kuvan aihe tiedostonimestä ja kuvan tekstistä, ja etsi vastaava vaihe tai sivu (esim. `search-console` → vaihe 13, `liitannaiset` → `/liitannaiset/`).
- Pääjutun sisältö: kuvan viesti + vaiheen teksti, vaiheet ja ”Mitä saavutetaan” -osio. Älä keksi mitään, mitä sivulla ei sanota.

## 3. Valitse kaksi ”Lue lisää” -nostoa
- Kaksi muuta Metamainonta-kansion 1200×628-kuvaa, mieluiten uusimmat ja pääjuttuun liittyvät, joita ei ole nostettu edellisellä viikolla.
- Jokaiselle: yläotsikko, otsikko, yksi virke ja tekstilinkki sivuston vastaavaan kohtaan.

## 4. Kirjoita sisalto.json
- Kansio `kirjeet/VVVV-vkNN/`, lähdekuvat kansioon `lahde/` (ei versionhallintaan).
- Mallina edellinen `sisalto.json`.
- Kirjoitussäännöt: aiherivi 30–50 merkkiä (n. 42), esikatseluteksti 80–100 merkkiä ja täydentää aiheriviä; tärkein ensin; sinä-puhuttelu; kappaleet 2–3 virkettä; yksi pää-CTA (verbi + hyöty); P.S.-rivi; ei CAPSia, huutomerkkejä eikä roskapostisanoja; päivämäärät muodossa 16.11.; kiire ja niukkuus vain todellisina; alt-teksti kertoo myös kuvan tekstin.

## 5. Rakenna ja tarkasta
- Pohja (`tyokalut/pohja.html.j2`) on rakennettu Driven Custobar-kirjemoduulien päälle. Älä poista moduulien `cb-module`-luokkia tai `data-generator-module-*`-attribuutteja.
```
python3 tyokalut/rakenna.py kirjeet/VVVV-vkNN
```
- Virheet korjataan ennen julkaisua. Varoitukset Custobar-paikkamerkeistä jäävät, kunnes `asetukset.json` päivitetään.
- Katso `kirje.png` ja `kirje-mobiili.png` silmämääräisesti.

## 6. Julkaise
- Commit ja push `main`-haaraan. GitHub Pages päivittää sivun parissa minuutissa.
- Kirjettä ei lähetetä automaattisesti: Juha kopioi HTML:n sivulta Custobariin, testaa ja lähettää.

# LohiAI-viikkokirje

Sivusto, joka tekee kerran viikossa uutiskirjeen LohiAI-tekoälymatkasta.

- **Pääviesti** tulee Facebook- ja Instagram-mainoksista: pääkuva on Google Driven *Metamainonta*-kansion 1200×628-kuva.
- **Sisältö** haetaan [LohiAI-sivustolta](https://lohiai.wordpress.com/): mitä kuvan aiheesta kerrotaan aikajanalla.
- **Lue lisää** -osiossa on kaksi muuta nostoa (kuva + otsikko + linkki).
- **Header ja footer** noudattavat LohiAI-sivuston ilmettä (oranssi AI-ribboni, ● LohiAI, tumma footer).

Selaussivu: https://taimenmiesai.github.io/sahkoposti/ – kirje näkyy kuvana (työpöytä ja mobiili), ja **Kopioi HTML-koodi** -napilla koodin saa suoraan Custobariin. Sivulla näkyvät myös aiherivi, esikatseluteksti, tekstiversio ja tarkastusten tulokset.

## Rakenne
```
asetukset.json            lähettäjä, footerin tiedot, Custobar-linkit, värit
tyokalut/pohja.html.j2    sähköpostipohja Driven Custobar-kirjemoduulien päälle (790 px, cb-module-lohkot)
tyokalut/rakenna.py       rakentaa kirjeen, kuvat, tekstiversion, tarkastukset ja kuvakaappaukset
kirjeet/index.json        arkisto
kirjeet/VVVV-vkNN/        sisalto.json + rakennetut tiedostot
VIIKKOAJO.md              viikoittaisen ajon ohje
```

## Custobar-moduulit
Pohja käyttää Driven uutiskirjepohjien kansion Custobar-moduuleja (Header, Text, Title, Hero image, Title + text + button, Line divider, Product × 2, Footer). Moduulien `cb-module`-rakenne, luokat ja `data-generator-module-*`-attribuutit on säilytetty, jotta Custobarin editori tunnistaa lohkot. Custobarin tagit:
- `--weblink--` avaa selaimessa
- `--unsubscribe_link--` peruutuslinkki
- `--first_name--` etunimi

## Ennen ensimmäistä lähetystä
1. Lisää `asetukset.json`-tiedostoon tietosuojaselosteen osoite (`CUSTOBAR_TIETOSUOJASELOSTE`) ja halutessasi tilausasetussivun osoite.
2. Tarkista testilähetyksellä, miltä tervehdys näyttää, jos etunimi puuttuu.
3. Lähetä testikirje itsellesi (Gmail, Outlook, Apple Mail, myös tumma tila).

## Tarkastukset
Rakennus tarkastaa mm. aiherivin ja esikatselutekstin pituuden, HTML:n koon (Gmailin 102 kt raja), pääviestin tekstinä ennen kuvaa, yhden pää-CTA:n, alt-tekstit, kuvien koon, linkit ja UTM-seurannan, värikontrastit (WCAG), lakisääteiset footer-osat sekä suomen kirjoitusasun yleisimmät virheet.

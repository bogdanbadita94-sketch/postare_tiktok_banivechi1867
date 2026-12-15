---
name: tiktok-bani-vechi
description: Creează videoclipuri verticale (TikTok, minim Full HD, max. 10 s) cu monede românești reale în rotație, câte un clip per monedă, cu textele și benzile verzi ale contului bani.vechi, pentru descărcare manuală. Folosește când utilizatorul cere clipuri cu monede românești.
---

# Reguli actuale — 17 noiembrie 2026

Instrucțiunile curente ale utilizatorului din chat au prioritate față de acest fișier; acest fișier are prioritate față de istoricul vechi (mini-reclame, povești, slideshow-uri, muzică trending, publicare autonomă).

## Modul „surprinde-mă” (24 noiembrie 2026, de la utilizator)
Când utilizatorul spune „surprinde-mă” (sau o formulare apropiată), nu cere opțiuni și nu cere fotografii. Execută singur până la un clip livrat:
- Alege o monedă românească pe care n-ai mai făcut-o. Nu repeta ultimele 3 clipuri-surpriză: 20 lei 1939 (Sincona 3485), 20 lei 1930 London Mihai I (Pegasus am310), 10 lei 1930 Paris Carol II (Pegasus am312). Verifică manifestele din previews/ înainte de a alege.
- Caută pe toate sursele permise (acsearch, Katz, CoinArchives, Sincona, Künker, Pegasus, CNG, NumisBids, Numisquare, RomanianCoins etc.), nu doar pe una. Continuă până găsești o monedă care se potrivește; nu te opri la prima încercare eșuată.
- Calitate: fotografie reală, 2000 px sau 1500 px raw, cu ambele fețe complete și fără carcasă tăind marginea. Moneda trebuie să aibă cel puțin ~900 px pe lat în sursă. Mărire permisă până la 2,1×; peste 2,1× nu folosi sursa (nu cere aprobare, caută alta).
- Grad: OBLIGATORIU minimum XF (vezi „REGULA GRAD MINIM XF” de mai jos); MS/UNC preferat, apoi AU/AUNC, apoi XF. Fotografia și gradul trebuie să fie din aceeași sursă (aceeași piesă).
- Stil: rotire 3D, moneda în picioare, cu cant, umbre și reflexie, ca în clipul de referință din noiembrie 2026 (`scripts/render_3d.py`).
- Livrare: clip în previews/ cu manifest JSON (sursă, hash-uri, grad, mărire, limitări), commit și push pe branch-ul de lucru, apoi trimite fișierul utilizatorului. Dacă o limitare de calitate rămâne, spune-o în mesajul final, dar nu opri livrarea.
- Nu întreba utilizatorul ce monedă vrea și nu-i cere să trimită poze. Dacă după toate sursele nu găsești nimic care respectă regulile, spune exact ce ai verificat și ce blochează.

## Livrare obligatorie (24 noiembrie 2026, de la utilizator)
- Nu te oprești până nu livrezi un videoclip finalizat (MP4 verificat, manifest, commit și push, fișierul trimis utilizatorului). Oprirea e permisă doar pentru un blocaj real pe care l-ai verificat, nu pentru o eroare pe care o poți ocoli.
- Erori de descărcare (429, timeout, pagină de eroare): reîncearcă cu pauze crescătoare, apoi încearcă alt host, alt URL (fișier, thumbnail, pagina lotului), alt exemplar sau altă sursă. Verifică întotdeauna că fișierul descărcat e imagine (PIL) înainte să-l folosești; o pagină HTML salvată cu extensie .png nu e fotografie.
- Dacă o sursă e blocată, treci la următoarea din listă și continuă căutarea; nu termina cu „nu am reușit” după o singură încercare.
- Dacă nu reușești cu o monedă (fotografie blocată, lipsă de față, rezoluție mică), treci imediat la altă monedă și caută în continuare, până livrezi un videoclip. Nu aștepta indefinit o singură descărcare: reîncercarea în fundal e opțională, căutarea altei monede e obligatorie.
- Nu cere utilizatorului opțiuni sau fotografii. Dacă chiar nu există nicio sursă utilizabilă, spune exact ce ai încercat (hosturi, erori, URL-uri) și ce ar debloca.

## Răspunsul către utilizator (8 decembrie 2026, de la utilizator)
- Trimite DOAR videoclipul, fără alte explicații.
- Explicații scurte și sumare numai când există o problemă (ex.: nu se găsește poză ≥800 px, defect vizibil, sursă incertă). În rest: doar video și atât.

## Fără repetări (8 decembrie 2026, de la utilizator)
- NICIODATĂ nu face video cu o monedă pentru care există deja un video în trecut, chiar dacă găsești alte poze, alt exemplar, alt grad sau altă variantă de revers. „Aceeași monedă” = aceeași valoare nominală + același an (ex.: 100 lei 1939 = folosită, indiferent de variantă).
- Înainte de a alege, verifică lista: `ls previews/*.mp4` în acest repo și `videos/` în repo-ul de postare; dacă valoarea+anul apar deja, alege altceva.

## Format
- Câte un videoclip separat pentru fiecare monedă indicată.
- Dacă nu se precizează altfel: maximum 10 secunde, vertical 9:16, minim Full HD (1080×1920), MP4 H.264/yuv420p, faststart, compatibil cu telefonul.
- FĂRĂ SUNET: export fără pistă audio, fără muzică sau efecte.

## Monede și fotografii
- REGULA 800 px (7 decembrie 2026, de la utilizator): folosește numai fotografii în care moneda are diametrul de minimum 800 px în sursă. `scripts/render_3d.py` refuză automat fețele sub 800 px (excepție doar pentru pozele trimise de utilizator, marcate `"user_photo": true`). Pegasus (~400–520 px) nu mai este acceptat; caută la Sincona (~980 px), Künker, Heritage, NGC/PCGS imagini mari.
- Dacă nu găsești o monedă românească cu poze de minimum 800 px, caută monede din Transilvania (Siebenbürgen / Transylvania: taleri, ducați, guldeni, denari ai principilor), cu aceeași regulă de 800 px.
- Ordinea: ÎNTÂI monede românești; Transilvania doar ca rezervă sau la cerere explicită (nu continua cu Transilvania din proprie inițiativă).
- Surse cu poze mari (verificat 8 dec 2026): Künker arhivă `https://www.kuenker.de/search?search=Rum%C3%A4nien%20K%C3%B6nigreich&tab=archive&p=N&limit=96&order=price-desc` (Playwright; poze S3 `kuenker.s3.eu-central-1.amazonaws.com/images/auction/<id>/<lot5>q00.jpg`, ~2600 px, monedă ~1280 px pentru licitațiile recente); Sincona `https://auktionen.sincona.com/en-us/auctions/lots?$page=1&$maxpagesize=100&s=<termen>` (licitațiile ≥73 au ~2000 px; cele vechi 20–66 au doar ~1200 px = sub 800 px moneda).
- REGULA SURSE (12 dec 2026, de la utilizator): caută monede românești PESTE TOT pe internet, nu doar pe Künker/Sincona. Când o sursă e epuizată, treci la următoarea; Transilvania numai după ce TOATE sursele accesibile sunt epuizate (medaliile românești au prioritate față de Transilvania).
- CoinArchives (agregă zeci de case: NAC, Numisbalt, Universum, Rauch, Leu, Bolaffi, CGB, MDC, Katz etc.): `curl "https://www.coinarchives.com/w/results.php?search=romania+lei&s=0&results=100"` (paginare cu `s=100,200…`; încearcă și `rumänien`, `roumanie`, nominal+an). Pozele `media.coinarchives.com/.../img/<casa>/<licitatie>/imageNNNNN.jpg` se descarcă direct; verifică mărimea (Numisbalt, Universum, NAC ~2000 px = monedă ~990 px; Katz/AMS/WAG ~1400–1600 px = sub 800, NU).
- Folosește fotografii reale, de calitate foarte bună, din surse numismatice credibile: Numista, RomanianCoins, NumisBids, case de licitații, PCGS, NGC.
- Respectă anul, valoarea nominală și gradul cerut. Pentru MS, PF sau SP verifică gradarea într-o sursă de licitație sau într-un registru de certificare credibil (PCGS/NGC). Dacă nu se cere un grad, preferă exemplare UNC/Mint State certificate și menționează gradul real al exemplarului folosit.
- Nu genera, retușa, recolora sau „înfrumuseța” moneda. Păstrează aspectul fotografiei originale; se permite doar decuparea pentru montaj.
- Alege fotografii suficient de mari și clare ca moneda să fie cât mai mare în clip fără să devină neclară (fără mărire peste rezoluția sursei).
- Verifică decupajul înainte de export: toată circumferința monedei vizibilă, fără margini tăiate sau ascunse. Dacă fotografia nu permite un decupaj complet și clar, caută alta.
- Dacă fundalul nu este negru, elimină numai fundalul din jurul monedei și pune moneda pe negru uniform. Nu modifica moneda.
- Ambele fețe trebuie să provină din fotografii autentice ale aceleiași monede (același exemplar); nu inventa fața, cantul sau detalii care nu apar în surse. Fără inscripții oglindite.

## Animație și aspect
- Moneda se rotește lin și continuu în jurul axei verticale, cu trecere naturală între fețe, fără oprire pe muchie și fără cadru separat cu cantul.
- Text alb, mare, îngroșat, centrat, prezent de la primul la ultimul cadru.
- Sus, două rânduri, cât mai mare posibil:
  Cumpăr bani vechi,
  bancnote, monede, medalii
- Jos, două rânduri, cât mai mare posibil:
  Poze pe whatsapp
  0753 512 556
- Fiecare bloc de text stă pe o singură bandă verde continuă care acoperă tot textul (nu benzi separate pe rând).
- Benzile sunt cât mai aproape de monedă, aproape de marginea ei, dar fără să o atingă sau să o acopere în niciun cadru.
- Moneda rămâne mare în cadru și textul foarte vizibil, în stilul clipurilor contului TikTok bani.vechi.

## Verificare și livrare
- Verifică vizual clipul final, inclusiv cadre din timpul rotației: claritatea fotografiei, circumferința completă, poziția monedei, text, benzi (fără suprapunere cu moneda).
- Confirmă durata, rezoluția și formatul vertical al fiecărui fișier (ffprobe) și lipsa audio.
- Salvează clipurile în previews/ (cu un manifest JSON: surse, hash-uri, gradare) și dă un link separat de descărcare pentru fiecare videoclip; opțional un ZIP cu toate.
- Include sursele fotografiilor și ale gradărilor. Spune clar dacă fotografia folosită nu reprezintă exact exemplarul gradat din sursa de licitație.
- Nu publica pe TikTok decât la cerere explicită. Contul este @bani.vechi1867, niciodată vechiul @bani.vechi. Nu modifica requests/current.json sau requests/approved-video.json și nu declanșa workflow-uri de publicare.

## Monede mari (regulă obligatorie din 18 noiembrie 2026)
- Doar videoclipuri cu monede MARI: diametrul monedei în cadru trebuie să fie de cel puțin ~1000 px pe telefon. Nu face niciun clip cu monedă mică (ex. 474–491 px) și nu accepta o variantă mai mică fără cererea explicită a utilizatorului.
- Dacă sursa are sub ~900 px pe monedă, caută altă fotografie (alt exemplar, alt AA, alt site). Mărirea peste rezoluția sursei este permisă până la 2,1× (vezi mai jos); se trece în manifest (`upscale: true`, factor, limitare).
- Aspect: benzile de text stau la marginile de sus și de jos ale cadrului (`"layout": "edge"`, marjă 60 px); moneda ocupă centrul. Textele rămân aceleași.
- Specificația pentru clipurile noi: `"coin_width": 1000`, `"layout": "edge"`, `"upscale": true` când sursa e mai mică, `"flood": true` și `"trim_white": true` dacă fotografia e cu slab NGC/PCGS.

## Mărire și surse cu monedă tăiată (18 noiembrie 2026, aprobat de utilizator)
- Mărire maximă: 2,1× peste sursă, în orice clip (regula utilizatorului, 24 noiembrie 2026). Peste 2,1× nu se folosește sursa: se caută alta. Nu se mai cere aprobare pentru depășirea limitei.
- Înainte de render, verifică că toată circumferința monedei e vizibilă în fotografie. Dacă holderul (slab) sau capsula taie marginea, nu folosi fotografia: moneda rămâne cu margini tăiate.
- Specificații cu prag de alb mai permisiv (`"trim_min": 215`) pentru colțurile de plastic de slab lipite de margine; `"trim_white": true`, `"flood": true`, `"upscale": true`, `"layout": "edge"`, `"coin_width": 1000`.

## Ordinea de căutare: MS, apoi AU58 (regulă din 18 noiembrie 2026)
- Caută mai întâi exemplare MS (NGC/PCGS), pe toate sursele: Pegasus, acsearch, CoinArchives, Katz, Heritage, Numisbids etc., nu doar un site.
- Dacă nu găsești niciun MS cu fotografie utilizabilă, poți folosi un AU58 (sau AUNC descris de casa de licitații, dacă AU58 nu există), cu fotografie curată. Marchează în manifest că e fallback și nu grad MS, și spune-o utilizatorului înainte de publicare.
- Exclude fotografiile unde slab-ul taie marginea monedei sau moneda e curățată fără a fi declarată clar în sursă.

## Calitatea fotografiei: regula de prioritate (19 noiembrie 2026, de la utilizator)
- Caută fotografia cu cea mai bună calitate, pe toate sursele (CoinArchives, Katz, Numimarket, Heritage, Solidus, Numisbalt, Coins.ee etc.), nu doar Pegasus.
- Ordine de preferință: fotografie raw (fără slab), 2000 px, ambele fețe complete, monedă ≥ ~900 px → fotografie raw 1500 px → fotografie cu slab NGC/PCGS (doar dacă nu există alternativă și marginea e întreagă) → fotografii de ~400-500 px (ultimul resort).
- Nu alege un exemplar doar pentru grad dacă fotografia lui e mai slabă decât alternativa, cu excepția cazului în care utilizatorul cere explicit gradul.
- Verifică pe fotografie: slab-ul nu acoperă marginea, monedele nu sunt tăiate, fundalul nu e reflexie puternică. Dacă fitul de margine dă abatere > 5 px, verifică vizual înainte de render.

## Termeni pentru monede necirculate (UNC) în toate limbile (20 noiembrie 2026, de la utilizator)
Consideră UNC orice descriere care indică o monedă necirculată, inclusiv:
- Română: UNC, necirculată, nouă, stare de emisiune, FDC, SPL/FDC
- Engleză: UNC, Uncirculated, Mint State, MS, BU, Brilliant Uncirculated, Choice BU, Gem BU, Proof-like (cu grad MS)
- Italiană: FDC (Fior di Conio), SPL/FDC, SPL-FDC, Q.FDC (quasi FDC)
- Franceză: FDC (Fleur de Coin), SPL-FDC, Neuf, Non circulé, Pièce neuve, Qualité FDC
- Germană: Stempelglanz, St., Stgl., Vorzüglich-Stempelglanz, vz-st, Prachtexemplar, bankfrisch (bancnote), Unzirkuliert
- Spaniolă: SC (Sin Circular), FDC (Flor de Cuño), EBC+ (cu grad), Nuevo
- Portugheză: FC (Flor de Cunho), Sem circulação
- Poloneză: stan menniczy (mennicze), Ms, Ms-
- Olandeză: FDC (Fleur de Coin), vrijwel UNC
- Rusă: UNC, Пруф-подобный (nu contează ca UNC dacă e proof)
Termeni de bază explicit acceptați (obligatoriu, indiferent de limbă): SPL, FDC, SPL/FDC, Stempelglanz (St., Stgl., vz-St.).
Termeni acceptați suplimentar la cererea utilizatorului (20 noiembrie 2026): AU, aUNC, aunc, AUNC.
Excludere: VF, F, VG și orice grad sub XF (XF/EF acceptat de la 15 dec 2026, vezi regula de mai jos). Dacă o sursă scrie „SPL/FDC”, „SPL-FDC” sau „Q.FDC”, e acceptat ca UNC conform regulii utilizatorului.

## Unelte și surse care funcționează din cloud
- Utilizatorul NU trimite și NU încarcă fotografii, niciodată. Cererea de a trimite poze este interzisă: caută, descarcă, verifică și montează singur. Dacă nu găsești fotografia cerută (de ex. gradul MS), cauți în continuare: alte licitații, alți ani sau alte surse din lista de mai jos, până găsești un exemplar cu fotografie mare.
- Sursa de căutare principală: acsearch.info (linkuri de descriere, grade, data). Imaginile mari se iau de la casa de licitații sau de pe media.coinarchives.com (2000×1000 px, funcționează pentru lotviewer din CoinArchives). Miniaturile acsearch și thumb-urile Heritage (340 px) nu sunt suficiente.
- CNG (cngcoins.com) e accesibil: pagina lotului e `Coin.aspx?CoinID=<id>`, iar fotografia `/photos/big/<photoid>.jpg` (500 px) sau `/photos/enlarged/<photoid>.jpg` (800 px, cea mai mare disponibilă). Căutarea CNG nu merge, dar ID-urile din aceeași colecție sunt consecutive (ex. Lissner: 262471–262500 pentru România).
- Dimensiunea minimă: fotografia trebuie să dea o monedă de cel puțin ~900 px pe ecran. Cu 800 px pe două fețe (~220 px fiecare) nu e suficient; nu o mări artificial.
- Loturile MS din 1881 V (Wien) găsite până acum: Heritage 3118/31030 (PCGS MS63), Solidus 63 lot 42 (NGC MS64), CNG Lissner 836 (NGC MS63). Imaginile lor mari nu sunt încă accesibile.
- Numista, Heritage (coins.ha.com), NumisBids, NGC, PCGS și RomanianCoins au protecție anti-bot; nu o ocoli. Folosește acsearch.info (căutare liberă, descrieri și grade) pentru a găsi loturi, apoi fotografia mare la casa de licitații: KATZ (katzauction.com, imagini 2000 px pe katzauction.b-cdn.net, pagina se randează cu Playwright).
- Evită fotografiile cu monede în capsulă dacă ghearele acoperă bordura; preferă fotografii fără capsulă sau capsule fără gheare.
- `scripts/fit_coin_ellipse.py foto.jpg out.json "[cx_st,cy_st,cx_dr,cy_dr]"` potrivește conturul fiecărei fețe; `scripts/render_rotation.py spec.json previews/<id>-rotatie-telefon.mp4 [cadre]` randează clipul (vezi `assets/2-lei-1875-unc/spec.json`). Verifică apoi cu ffprobe și inspectează cadrele.

## Mod de lucru
- Pașii reversibili de creare/verificare sunt autorizați fără confirmări repetate. Fără achiziții sau servicii plătite. Nu pretinde verificări neefectuate.
- Dacă descărcarea sau verificarea eșuează într-un loc, caută alte fotografii, alte licitații, arhive publice sau exemplare certificate. Nu ocoli restricțiile de acces și nu inventa gradarea ori proveniența.
- Dacă moneda cerută nu are deloc fotografii accesibile cu stare verificabilă, anunță clar situația și propune cea mai apropiată alternativă (sau folosește o fotografie reală bună cu starea declarată corect).
- Istoricul este în state/publishing.json și în manifestele din previews/. Un clip generat nu este o postare publicată.

## Viteza de rotire (render_3d.py)

Parametrul `turns` din spec-3d.json controleaza cat de mult se roteste moneda in clip (implicit `1.0` = o rotatie completa in 9 s). Pentru o rotire mai lenta se foloseste o valoare sub 1 (ex. `0.85` = 306 grade). Clipul se termina atunci inainte de o rotatie completa, deci la repetarea automata exista un mic salt; se mentioneaza in manifest si in raspunsul catre utilizator.

## Eliminarea ghearelor capsulei (regulă permanentă)

Regulă stabilită de utilizator (2026-12-01): la **orice clip nou cu o monedă gradată** (în capsulă NGC, PCGS etc.), dacă în fotografie se văd ghearele/piciorușele capsulei pe marginea monedei, **le elimini automat și refaci marginea**, fără să mai întrebi, exact ca la 500 lei 1945 (commit 9a506c2).

Cum se face:
1. Încadrezi fețele cu `scripts/fit_white_edge.py` (cx, cy, R pentru fiecare față).
2. Rulezi `python scripts/fill_claws.py original.jpg ...-fara-gheare.png cx cy R [cx cy R]`. Ghearele se detectează pe bordura exterioară, iar locul lor se completează cu bordura reală a aceleiași monede, copiată prin rotire, cu tranziție netedă. Pixelii albi aduși din afara conturului se anulează automat. Nu se adaugă detalii inexistente și nu se atinge restul monedei (portret, legendă, stemă, câmp).
   Pentru monede palide (argint, nichel, aluminiu) sau gheare care intră adânc în câmp, folosești `--tight` (`fill_claws.py --tight ...`): înlocuiește doar pixelii ghearelor și alege automat un unghi-sursă fără litere. Dacă modul normal copiază litere sau strică dentiția, treci pe `--tight`. Modurile se pot combina pe fețe: rulezi întâi o față cu un mod (ieșire intermediară), apoi cealaltă față cu celălalt mod pe rezultat.
3. Verifici mărit fiecare zonă reparată (înainte/după) și conturul în cadrele clipului: fără pete sau crestături albe. Dacă rămân urme pe margine, mărești `inset` în spec (2–2,5 px).
4. Păstrezi fotografia originală; spec-ul folosește imaginea `-fara-gheare.png`.
5. În manifest declari retușul ca aprobat de utilizator (ce s-a reconstruit și cum), iar în răspuns îl menționezi pe scurt.

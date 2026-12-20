<div align="center">

<img src="docs/img/logo.png" width="148" alt="Sigla CiorbaOS: un castron de ciorbă aburindă">

# CiorbaOS 🍲

**Bors Desktop · Ciorba Store · în română de la început · fără snap-uri**

> *„Îți face atât de poftă, încât te oprești din muncă.”*

Ubuntu 24.04 LTS la bază, o sesiune GNOME făcută special deasupra, o temă cu roșie și smântână,
magazin de aplicații propriu și un instalator. Glumele stau în nume, niciodată în mesajele de eroare.

<img src="docs/img/desktop.png" width="860" alt="Sesiunea live Bors Desktop: fundal întunecat cu un castron aburind, fereastra Bun venit, temperatura ciorbei în bara de sus">

<sub>Captură reală a sesiunii live, făcută de testul de pornire din CI (UEFI, QEMU).</sub>

</div>

> **Stare: versiunea 0.5 „Sare”** (versiunea de reparații și de temă după 0.4 „Cimbru”). Fiecare ISO este construit și
> pornit de test de GitHub Actions (amd64: BIOS, UEFI și Secure Boot; arm64: UEFI). Capturile de mai jos vin din acele
> rulări sau chiar din aplicații. **Instalarea completă pe disc nu este încă dovedită:** în 0.5 pasul de bootloader a dat eroare
> într-o instalare de probă (cauza a fost găsită și reparată în ramura de dezvoltare, dar repararea nu e încă într-o versiune
> publicată). Citește [Ce e testat și ce nu](#ce-e-testat-și-ce-nu) înainte să o pui pe un calculator la care ții.

## Privire de ansamblu

<table>
<tr>
<td width="50%"><img src="docs/img/grub.png" alt="Meniul de pornire GRUB în română peste fundalul întunecat"><br><sub><b>Meniul de pornire.</b> Opțiuni în română peste fundalul „Ciorbă de Seară”.</sub></td>
<td width="50%"><img src="docs/img/welcome.png" alt="Fereastra Bun venit cu bannerul Instalează CiorbaOS"><br><sub><b>Bun venit.</b> Instalezi, alegi întunecat sau luminos, sari la lucrurile de bază.</sub></td>
</tr>
<tr>
<td colspan="2"><img src="docs/img/store.png" alt="Ciorba Store cu aplicații Flathub și siglele lor"><br><sub><b>Ciorba Store.</b> Arhiva Ubuntu și tot Flathub, cu sigle adevărate, categorii și căutare. Zero snap-uri, extra smântână.</sub></td>
</tr>
<tr>
<td colspan="2"><img src="docs/img/icons.png" alt="Pictogramele desenate ale aplicațiilor: Cuptor, Oala, Abac, Frigider, Gustă, Rețetar, Borcan, ..."><br><sub><b>Fiecare aplicație implicită are pictograma ei desenată</b> (Cuptor, Oala, Abac, Frigider, Gustă, Rețetar, Borcan, Cămara, Gusturi, Lingura, Televizorul, Vitrina, Mirodenii, ...). Desenate din cod, fără imagini gata făcute.</sub></td>
</tr>
<tr>
<td colspan="2"><img src="docs/img/wallpapers.jpg" alt="Cele două fundaluri: Ciorbă de Seară (întunecat) și Smântână (luminos)"><br><sub><b>Două fundaluri:</b> <i>Ciorbă de Seară</i> (întunecat, cel implicit) și <i>Smântână</i> (luminos).</sub></td>
</tr>
</table>

## Ce primești

| Ce | Cum se numește în CiorbaOS | Ce este de fapt |
|---|---|---|
| Desktop | **Bors Desktop** | sesiune GNOME 46 (`bors`) cu dock-ul Ubuntu, bară de sus tematizată și un meniu Bors |
| Magazin de aplicații | **Ciorba Store** | interfață pentru apt + Flathub (GTK4/libadwaita), **fără snap-uri** |
| Fereastra de întâmpinare | **Bun venit** | alegi tema, scurtături, „Instalează CiorbaOS” pe ISO-ul live; pe sistemul instalat se deschide o singură dată |
| Instalator | **Instalează CiorbaOS** | [Calamares](https://calamares.io), UEFI (și BIOS pe amd64) |
| Setări rapide (ale noastre) | **Gusturi** | aspect, culoare, fundal, bară și dock, obiceiuri de bucătar |
| Fișiere / Terminal / Editor de text | Cămara / Oala / Lingura | Nautilus / kitty / Text Editor |
| Setări / Monitor de sistem | Setări de sistem / Cuptor | GNOME Settings / System Monitor |
| Browser / Calculator | Gustă / Abac | Epiphany / Calculator |
| Discuri / Arhive / Video | Frigider / Borcan / Televizorul | Disks / File Roller / Totem |
| Copii de rezervă | Murături | Déjà Dup |
| Terminal (afișează imagini) | **Oala** | kitty, singurul terminal; `ciorbafetch` arată informații de sistem lângă o poză cu ciorbă |

Aplicațiile redenumite își păstrează funcția adevărată drept cuvânt de căutare („Terminal” tot găsește Oala).

**Calculatorul e o oală cu ciorbă.** Bara de sus arată *temperatura ciorbei*: încărcarea procesorului și (unde există
senzori) temperatura hotărăsc dacă ciorba e prea fierbinte, rece ca gheața sau perfectă, iar dedesubt o frază simplă explică ce înseamnă.

**Aspect și mișcare.** Implicit e „Ciorbă caldă” (întunecat); „Smântână” (luminos) e la un click distanță în *Bun venit* sau în *Gusturi*.
Animațiile sunt puțin mai rapide decât în GNOME-ul obișnuit și respectă mereu setarea de sistem pentru reducerea animațiilor.

## Merge din prima

* **Aplicații:** Ciorba Store răsfoiește arhiva Ubuntu și *tot* Flathub (categorii, căutare, sigle, pagini cu detalii).
  Instalatorul îți dă un set gata făcut (*Ciorbă simplă, de birou, creativă, de programator, de gamer, cu de toate*) și
  aplicații în plus; dacă nu e internet în timpul instalării, restul se instalează oricum, iar Bun venit îți oferă o nouă încercare.
* **Media:** codecuri GStreamer good/bad/ugly + libav și miniaturi video, fără pași în plus.
* **Imprimare și scanare:** CUPS cu Gutenprint, HPLIP, Brother și imprimante PDF, imprimante din rețea prin Avahi,
  scannere fără drivere (`sane-airscan`), trimitere de fișiere prin Bluetooth.
* **Drivere pentru placa video și Wi-Fi:** lansatorul **Drivere** și o opțiune în instalator care rulează `ubuntu-drivers install`
  pentru NVIDIA și cipuri Wi-Fi proprietare.
* **Mașini virtuale:** open-vm-tools (plus montarea `/mnt/hgfs` pentru foldere partajate), unelte VirtualBox pe amd64, agenți QEMU/SPICE.
* **Actualizări:** actualizările de securitate se instalează singure (niciodată repornire automată); restul apar în Ciorba Store,
  iar bara de sus îți spune o dată pe zi când sunt actualizări „gata de gătit”.

### Ce aduce 0.5 „Sare”

* **Teme care chiar schimbă ceva:** bara de sus, panoul de notificări, vizualizarea de aplicații, dosarele, dock-ul și aplicațiile
  GTK urmează aspectul ales (întunecat sau luminos) și culoarea preferată. Dock-ul se recolorează odată cu aspectul.
* **Gusturi:** aplicația noastră pentru setări rapide, în română, în locul panoului englezesc „Ubuntu Desktop” din Setări:
  aspect, culoare, fundal, poziția și mărimea dock-ului, animații, obiceiuri de bucătar și un buton „Toate setările”.
* **Traduceri în plus:** panouri și texte din Setări pe care pachetele Ubuntu nu le au în română sunt completate de noi.
* **Dock mereu vizibil**, ca pe macOS (se poate ascunde automat din Gusturi).
* **Bun venit se deschide o singură dată** pe sistemul instalat și nu mai e în dock.
* **Rețea:** reparat lipsa DNS din 0.4 (lipsea `systemd-resolved`).
* **Dosare în lista de aplicații:** „Sertarul cu unelte” și „Raftul cu condimente”, cu pictograme desenate pentru uneltele de sistem.

## Cum o obții

Ia ISO-ul de pe **[pagina Releases](../../releases)**: `ciorbaos-<versiune>-amd64.iso` pentru PC-uri obișnuite și mașini
virtuale, `ciorbaos-<versiune>-arm64.iso` pentru ARM (vezi mai jos), fiecare cu un fișier `.sha256` pentru verificare.
Fișierele sunt de câteva sute de MiB până la ~1,7 GiB, așa că alege un descărcător care poate relua descărcarea dacă ai internet lent.

```sh
sha256sum -c ciorbaos-0.5.0-amd64.iso.sha256
```

(Dacă un ISO depășește vreodată limita de 2 GiB a GitHub, apare în bucăți `.partNN`: lipește-le cu
`cat ciorbaos-<versiune>-amd64.iso.part* > ciorbaos-<versiune>-amd64.iso` și verifică apoi suma.)

Scrie-l pe un stick USB cu balenaEtcher, Fedora Media Writer sau `dd`. O mașină virtuală merge la fel de bine
(4 GB RAM și 25 GB disc; activează EFI).

## Instalare

1. Pornește de pe stick. Opțiunile din meniu sunt în română; prima pornește sesiunea live.
2. *Bun venit* se deschide singură: **Instalează CiorbaOS** (și există o pictogramă pe desktop).
3. Urmează Calamares: limbă, regiune, tastatură, **disc** (implicit e *șterge discul*: este distructiv, citește sumarul),
   utilizator, aplicații, sumar. Repornește când ți se cere.

Minim: 2 GB RAM (recomandat 4), 12 GB disc, PC pe 64 de biți cu UEFI (BIOS merge doar pe amd64). Secure Boot folosește
shim-ul și GRUB-ul semnate de Ubuntu.

**Dacă după instalare rămâi la un prompt `grub>`:** pornește din nou ISO-ul live, montează discul instalat și rulează
`grub-install` și `update-grub` dintr-un `chroot`. Spune-ne pe ce versiune s-a întâmplat.

## arm64 (calculatoare și mașini virtuale ARM)

Există o a doua construcție, separată, pentru ARM pe 64 de biți: **Actions → „Build CiorbaOS ISO (arm64)”**.
Folosește aceleași scripturi (`ARCH=arm64`) pe runner-ul ARM nativ al GitHub și este **doar UEFI** (pe arm64 nu există BIOS).
E gândită pentru mașini virtuale ARM, de exemplu VirtualBox, UTM, VMware Fusion sau Parallels pe un Mac cu Apple Silicon,
sau mașina `virt` din QEMU, și pentru plăci ARM care pornesc ISO-uri UEFI standard. Plăcile de tip Raspberry Pi, care
au nevoie de firmware propriu, nu sunt acoperite.

Unele aplicații (de exemplu build-uri proprietare de pe Flathub) pot lipsi pe arm64. Pe un Mac cu Apple Silicon, instalarea
în VirtualBox nu are încă Guest Additions pentru arm64, deci fără clipboard partajat.

## Construiește-o singur (prin CI)

ISO-ul se construiește **doar în GitHub Actions**, niciodată de mână. Workflow-ul `.github/workflows/build-iso.yml` rulează
`build/build.sh` pe un runner Ubuntu 24.04, apoi pornește ISO-ul în QEMU în trei feluri (BIOS, UEFI, UEFI + Secure Boot) și
salvează capturile și jurnalul serial. Versiunile se publică tot din workflow-uri: **orice push pe ramura `deploy`** construiește
ISO-urile, le testează la pornire și publică o versiune al cărei titlu și descriere sunt mesajul commit-ului. Etichetele cresc
pe versiune minoră (`v0.5.0`, `v0.5.1`, ...; minorul vine din `OS_VERSION` în `build/config.env`). Workflow-urile amd64 și arm64
atașează ISO-urile la aceeași versiune (`build/ci/release.sh`).

Etapele (`build/stages/`): `deps → art → bootstrap → customize → squashfs → iso`.

* `art`: `artwork/generate.py` desenează pictogramele, fundalurile și imaginile pentru GRUB, Plymouth și instalator, pornind de
  la imaginile de brand din `assets/` (și SVG scris de mână pentru rest).
* `bootstrap`: `debootstrap` Ubuntu noble, minimal.
* `customize`: arta, apoi `overlay/` (un arbore care oglindește `/`), apoi `build/chroot/setup.sh` în chroot.
* `iso`: imagine hibridă BIOS + UEFI cu `xorriso`, pornire live casper, sume md5/sha256.

Lista de pachete: `build/packages.list` (instalate cu `--no-install-recommends`; fără snapd, fără Firefox snap, fără cloud-init).

## Licență

Codul și grafica noastră: **PolyForm Strict License 1.0.0** (vezi [LICENSE](LICENSE)). Le poți citi, rula și copia pentru
uz personal / necomercial; nu le poți distribui și nu poți face modificări sau lucrări derivate. Este „source-available”, nu open source.
Programele pe care e construit CiorbaOS (Ubuntu, GNOME, Calamares, Yaru, ...) își păstrează licențele lor: vezi [NOTICE.md](NOTICE.md).
Licența se instalează și odată cu sistemul, în `/usr/share/doc/ciorbaos/`.

## Note sincere

* **Animații.** GNOME ne lasă să reglăm viteza animațiilor din shell (`St.Settings.slow_down_factor`, pus la 0,8 de extensia Bors),
  duratele tranzițiilor CSS, întârzierile dock-ului, apariția ecranului de pornire și tranzițiile din aplicațiile noastre. Nu
  există butoane separate pentru fiecare efect al compozitorului, deci nu există „animație proprie la deschiderea ferestrei”.
  Animația de pornire a dock-ului e fixată de Ubuntu.
* **Română.** Aplicațiile noastre, prezentarea din instalator, intrările GRUB, ferestrele polkit și descrierile aplicațiilor sunt în
  română (scrise direct, fără gettext). Localizarea sistemului este `ro_RO.UTF-8`, deci aplicațiile GNOME o urmează prin pachetele
  de limbă Ubuntu; ce lipsește acolo completăm noi. Descrierile aplicațiilor Flathub din magazin rămân în engleză. Textele din terminal
  și jurnalele rămân în engleză, intenționat.
* **Tema și accentul.** Culoarea preferată se aplică aplicațiilor GTK și dock-ului; bara de sus și unele elemente ale shell-ului
  pot rămâne în roșu-tomată (aplicația spune asta deschis).
* **Marca Ubuntu.** `os-release` spune CiorbaOS (`ID_LIKE="ubuntu debian"`); `lsb-release` încă spune Ubuntu ca scripturile terțe
  să nu se strice. Actualizările de pachete pot rescrie fișiere de branding; un hook dpkg le pune la loc.
* **Sigla.** Sigla furnizată era o imagine raster, nu vectorială; este decupată din pătratul alb și pusă într-un SVG. Un vector
  adevărat ar fi mai clar la dimensiuni foarte mari.

## Ce e testat și ce nu

Verificat local (container de dezvoltare): numele pachetelor față de arhiva Noble, o simulare de instalare completă fără recomandări,
suprascrierea gsettings compilată cu `--strict` pe scheme reale, sintaxa shell/Python, fișierele desktop, YAML-ul Calamares (validat pe
schemele care vin cu pachetul), grafica generată (privită cu ochii), Ciorba Store, Bun venit și Gusturi rulând pe un ecran virtual,
logica pentru temperatura ciorbei și pentru teme cu teste unitare.

**Acoperit de CI la fiecare push (amd64 și arm64):** construcția completă, meniul GRUB, pornirea live casper, autentificarea
automată GDM, sesiunea Bors ajungând la desktop (capturile se salvează ca artefacte), BIOS + UEFI + Secure Boot pe amd64 și UEFI pe arm64.

**Neverificat încă pe hardware real sau într-o mașină virtuală pornită de mână:** o instalare completă pe disc cu Calamares
(inclusiv pasul de bootloader reparat în ramura de dezvoltare, setul de aplicații și opțiunea pentru drivere proprietare), prima
pornire a sistemului instalat, instalarea de aplicații din Ciorba Store (apt prin pkexec, Flatpak din Flathub), imprimarea,
integrarea cu VMware/VirtualBox, notificările și extensia Bors într-un GNOME Shell real, tema shell-ului în varianta luminoasă și
poziția siglei Plymouth pe VMware.

## Harta repo-ului

```
assets/     imaginile de brand furnizate (siglă, fundaluri, fotografie, avatar)
artwork/    generate.py (desen la construcție), prepare_assets.py (import o singură dată al imaginilor furnizate)
build/      lanțul de construcție de pe gazdă (ARCH=amd64|arm64); chroot/setup.sh rulează în imagine; ci/boot-test.py e testul QEMU
overlay/    fișierele copiate în imagine (oglindește sistemul de fișiere rădăcină), inclusiv tot codul aplicațiilor
tests/      verificări locale rapide (vezi tests/README.md)
AGENTS.md   regulile și ghidul de stil pentru oricine continuă lucrul (om sau model AI)
```

Licență: [PolyForm Strict 1.0.0](LICENSE), vezi [NOTICE.md](NOTICE.md).

---

CiorbaOS este un proiect independent, bazat pe Ubuntu 24.04 LTS. Nu este un produs oficial Ubuntu sau Canonical. Vezi [NOTICE.md](NOTICE.md) pentru mărci comerciale și pentru unde găsești sursele părților GPL.

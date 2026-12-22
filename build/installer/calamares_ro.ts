<?xml version="1.0" encoding="utf-8"?>
<!-- SPDX-License-Identifier: PolyForm-Strict-1.0.0 -->
<!-- SPDX-FileCopyrightText: 2026 mateimmo14 -->
<!-- Romanian text that Calamares 3.3.5 does not have, or has wrong. build/stages/40-customize.sh compiles this file to -->
<!-- /usr/share/calamares/lang/calamares_ro.qm, which Calamares loads instead of its built-in Romanian. -->
<!-- The dependency below is that built-in one: it still answers for every text that is not here. -->
<!-- A source text and its comment must match Calamares exactly. -->
<!DOCTYPE TS>
<TS version="2.1" language="ro_RO">
<dependencies>
    <dependency catalog=":/lang/calamares_ro"/>
</dependencies>
<context>
    <name>AboutData</name>
    <message>
        <source>Thanks to &lt;a href="https://calamares.io/team/"&gt;the Calamares team&lt;/a&gt; and the &lt;a href="https://app.transifex.com/calamares/calamares/"&gt;Calamares translators team&lt;/a&gt;.</source>
        <translation>Mulțumim &lt;a href="https://calamares.io/team/"&gt;echipei Calamares&lt;/a&gt; și &lt;a href="https://app.transifex.com/calamares/calamares/"&gt;traducătorilor Calamares&lt;/a&gt;.</translation>
    </message>
    <message>
        <source>&lt;a href="https://calamares.io/"&gt;Calamares&lt;/a&gt; development is sponsored by &lt;br/&gt;&lt;a href="http://www.blue-systems.com/"&gt;Blue Systems&lt;/a&gt; - Liberating Software.</source>
        <translation>Dezvoltarea &lt;a href="https://calamares.io/"&gt;Calamares&lt;/a&gt; este sponsorizată de &lt;br/&gt;&lt;a href="http://www.blue-systems.com/"&gt;Blue Systems&lt;/a&gt; - Liberating Software.</translation>
    </message>
</context>
<context>
    <name>AutoMountManagementJob</name>
    <message>
        <source>Managing auto-mount settings…</source>
        <comment>@status</comment>
        <translation>Se configurează montarea automată…</translation>
    </message>
</context>
<context>
    <name>Calamares::ProcessJob</name>
    <message>
        <source>Running command %1 in target system…</source>
        <comment>@status</comment>
        <translation>Se rulează comanda %1 în sistemul nou…</translation>
    </message>
    <message>
        <source>Running command %1…</source>
        <comment>@status</comment>
        <translation>Se rulează comanda %1…</translation>
    </message>
</context>
<context>
    <name>Calamares::Python::Job</name>
    <message>
        <source>Bad internal script</source>
        <translation>Script intern greșit</translation>
    </message>
    <message>
        <source>Internal script for python job %1 raised an exception.</source>
        <translation>Scriptul intern al etapei %1 s-a oprit cu o eroare.</translation>
    </message>
    <message>
        <source>Main script file %1 for python job %2 could not be loaded because it raised an  exception.</source>
        <translation>Fișierul principal %1 al etapei %2 nu a putut fi încărcat din cauza unei erori.</translation>
    </message>
    <message>
        <source>Main script file %1 for python job %2 raised an exception.</source>
        <translation>Fișierul principal %1 al etapei %2 s-a oprit cu o eroare.</translation>
    </message>
    <message>
        <source>Main script file %1 for python job %2 returned invalid results.</source>
        <translation>Fișierul principal %1 al etapei %2 a dat un rezultat nevalid.</translation>
    </message>
    <message>
        <source>Main script file %1 for python job %2 does not contain a run() function.</source>
        <translation>Fișierul principal %1 al etapei %2 nu conține funcția run().</translation>
    </message>
</context>
<context>
    <name>Calamares::PythonJob</name>
    <message>
        <source>Running %1 operation…</source>
        <comment>@status</comment>
        <translation>Se rulează etapa %1…</translation>
    </message>
    <message>
        <source>Boost.Python error in job "%1"</source>
        <comment>@error</comment>
        <translation>Eroare Boost.Python în etapa „%1”</translation>
    </message>
</context>
<context>
    <name>Calamares::QmlViewStep</name>
    <message>
        <source>Loading…</source>
        <comment>@status</comment>
        <translation>Se încarcă…</translation>
    </message>
    <message>
        <source>QML step &lt;i&gt;%1&lt;/i&gt;.</source>
        <comment>@label</comment>
        <translation>Pasul &lt;i&gt;%1&lt;/i&gt;.</translation>
    </message>
</context>
<context>
    <name>Calamares::RequirementsChecker</name>
    <message numerus="yes">
        <source>Waiting for %n module(s)…</source>
        <comment>@status</comment>
        <translation>
            <numerusform>Se așteaptă un modul…</numerusform>
            <numerusform>Se așteaptă %n module…</numerusform>
            <numerusform>Se așteaptă %n de module…</numerusform>
        </translation>
    </message>
    <message numerus="yes">
        <source>(%n second(s))</source>
        <comment>@status</comment>
        <translation>
            <numerusform>(o secundă)</numerusform>
            <numerusform>(%n secunde)</numerusform>
            <numerusform>(%n de secunde)</numerusform>
        </translation>
    </message>
    <message>
        <source>Requirements checking for module '%1' is complete.</source>
        <comment>@info</comment>
        <translation>Verificarea cerințelor pentru modulul „%1” s-a încheiat.</translation>
    </message>
    <message>
        <source>System-requirements checking is complete.</source>
        <comment>@info</comment>
        <translation>Verificarea cerințelor de sistem s-a încheiat.</translation>
    </message>
</context>
<context>
    <name>Calamares::ViewManager</name>
    <message>
        <source>Install Log Paste URL</source>
        <translation>Adresa jurnalului de instalare</translation>
    </message>
    <message>
        <source>Continue with Installation?</source>
        <comment>@title</comment>
        <translation>Începi instalarea?</translation>
    </message>
    <message>
        <source>The %1 installer is about to make changes to your disk in order to install %2.&lt;br/&gt;&lt;strong&gt;You will not be able to undo these changes.&lt;/strong&gt;</source>
        <comment>%1 is short product name, %2 is short product name with version</comment>
        <translation>Programul de instalare %1 urmează să modifice discul pentru a instala %2.&lt;br/&gt;&lt;strong&gt;Aceste modificări nu mai pot fi anulate.&lt;/strong&gt;</translation>
    </message>
    <message>
        <source>&amp;Install Now</source>
        <comment>@button</comment>
        <translation>&amp;Instalează acum</translation>
    </message>
    <message>
        <source>Go &amp;Back</source>
        <comment>@button</comment>
        <translation>Îna&amp;poi</translation>
    </message>
    <message>
        <source>Cancel the installation process without changing the system.</source>
        <comment>@tooltip</comment>
        <translation>Oprește instalarea fără să modifice sistemul.</translation>
    </message>
    <message>
        <source>Cancel Installation?</source>
        <comment>@title</comment>
        <translation>Oprești instalarea?</translation>
    </message>
    <message>
        <source>Do you really want to cancel the current install process?
The installer will quit and all changes will be lost.</source>
        <translation>Sigur vrei să oprești instalarea?
Programul de instalare se va închide, iar toate modificările vor fi pierdute.</translation>
    </message>
    <message>
        <source>The installation is complete. Close the installer.</source>
        <comment>@tooltip</comment>
        <translation>Instalarea s-a încheiat. Închide programul de instalare.</translation>
    </message>
    <message>
        <source>&amp;Next</source>
        <comment>@button</comment>
        <translation>&amp;Următorul</translation>
    </message>
    <message>
        <source>Installation Failed</source>
        <comment>@title</comment>
        <translation>Instalarea a eșuat</translation>
    </message>
    <message>
        <source>%1 can not be installed. Calamares was unable to load all of the configured modules. This is a problem with the way Calamares is being used by the distribution.</source>
        <comment>@info</comment>
        <translation>%1 nu poate fi instalat. Calamares nu a putut încărca toate modulele configurate. Problema ține de felul în care distribuția folosește Calamares.</translation>
    </message>
    <message>
        <source>&lt;br/&gt;The following modules could not be loaded:</source>
        <comment>@info</comment>
        <translation>&lt;br/&gt;Următoarele module nu au putut fi încărcate:</translation>
    </message>
</context>
<context>
    <name>CalamaresPython::Helper</name>
    <message>
        <source>Unparseable Python error</source>
        <comment>@error</comment>
        <translation>Eroare Python care nu poate fi interpretată</translation>
    </message>
    <message>
        <source>Unparseable Python traceback</source>
        <comment>@error</comment>
        <translation>Detalii Python care nu pot fi interpretate</translation>
    </message>
    <message>
        <source>Unfetchable Python error</source>
        <comment>@error</comment>
        <translation>Eroare Python care nu poate fi citită</translation>
    </message>
</context>
<context>
    <name>ChangeFilesystemLabelJob</name>
    <message>
        <source>Set filesystem label on %1</source>
        <comment>@title</comment>
        <translation>Setează eticheta sistemului de fișiere pe %1</translation>
    </message>
    <message>
        <source>Set filesystem label &lt;strong&gt;%1&lt;/strong&gt; to partition &lt;strong&gt;%2&lt;/strong&gt;</source>
        <comment>@info</comment>
        <translation>Setează eticheta &lt;strong&gt;%1&lt;/strong&gt; pentru partiția &lt;strong&gt;%2&lt;/strong&gt;</translation>
    </message>
    <message>
        <source>Setting filesystem label &lt;strong&gt;%1&lt;/strong&gt; to partition &lt;strong&gt;%2&lt;/strong&gt;…</source>
        <comment>@status</comment>
        <translation>Se setează eticheta &lt;strong&gt;%1&lt;/strong&gt; pentru partiția &lt;strong&gt;%2&lt;/strong&gt;…</translation>
    </message>
</context>
<context>
    <name>ChoicePage</name>
    <message>
        <source>Reuse %1 as home partition for %2</source>
        <comment>@label</comment>
        <translation>Refolosește %1 ca partiție home pentru %2</translation>
    </message>
    <message>
        <source>No swap</source>
        <comment>@label</comment>
        <translation>Fără swap</translation>
    </message>
    <message>
        <source>Reuse swap</source>
        <comment>@label</comment>
        <translation>Refolosește partiția swap</translation>
    </message>
    <message>
        <source>Bootloader location:</source>
        <comment>@label</comment>
        <translation>Locul programului de pornire:</translation>
    </message>
    <message>
        <source>Swap (no Hibernate)</source>
        <comment>@label</comment>
        <translation>Swap (fără hibernare)</translation>
    </message>
    <message>
        <source>Swap (with Hibernate)</source>
        <comment>@label</comment>
        <translation>Swap (cu hibernare)</translation>
    </message>
    <message>
        <source>Swap to file</source>
        <comment>@label</comment>
        <translation>Swap într-un fișier</translation>
    </message>
    <message>
        <source>After:</source>
        <comment>@label</comment>
        <translation>După:</translation>
    </message>
    <message>
        <source>&lt;strong&gt;Select a partition to shrink, then drag the bottom bar to resize&lt;/strong&gt;</source>
        <translation>&lt;strong&gt;Selectează o partiție de micșorat, apoi trage bara de jos pentru a o redimensiona&lt;/strong&gt;</translation>
    </message>
    <message>
        <source>%1 will be shrunk to %2MiB and a new %3MiB partition will be created for %4.</source>
        <comment>@info, %1 is partition name, %4 is product name</comment>
        <translation>%1 va fi micșorată la %2MiB, iar pentru %4 va fi creată o partiție nouă de %3MiB.</translation>
    </message>
    <message>
        <source>This storage device has one of its partitions &lt;strong&gt;mounted&lt;/strong&gt;.</source>
        <comment>@info</comment>
        <translation>Acest dispozitiv de stocare are una dintre partiții &lt;strong&gt;montată&lt;/strong&gt;.</translation>
    </message>
    <message>
        <source>This storage device is a part of an &lt;strong&gt;inactive RAID&lt;/strong&gt; device.</source>
        <comment>@info</comment>
        <translation>Acest dispozitiv de stocare face parte dintr-un &lt;strong&gt;RAID inactiv&lt;/strong&gt;.</translation>
    </message>
    <message>
        <source>This storage device already has an operating system on it, but the partition table &lt;strong&gt;%1&lt;/strong&gt; is different from the needed &lt;strong&gt;%2&lt;/strong&gt;.&lt;br/&gt;</source>
        <translation>Acest dispozitiv de stocare are deja un sistem de operare, dar tabela de partiții &lt;strong&gt;%1&lt;/strong&gt; este diferită de cea necesară, &lt;strong&gt;%2&lt;/strong&gt;.&lt;br/&gt;</translation>
    </message>
</context>
<context>
    <name>ClearMountsJob</name>
    <message>
        <source>Successfully closed mapper device %1.</source>
        <translation>Dispozitivul mapper %1 a fost închis.</translation>
    </message>
    <message>
        <source>Successfully disabled volume group %1.</source>
        <translation>Grupul de volume %1 a fost dezactivat.</translation>
    </message>
    <message>
        <source>Clearing mounts for partitioning operations on %1…</source>
        <comment>@status</comment>
        <translation>Se demontează partițiile de pe %1 înainte de partiționare…</translation>
    </message>
</context>
<context>
    <name>ClearTempMountsJob</name>
    <message>
        <source>Clearing all temporary mounts…</source>
        <comment>@status</comment>
        <translation>Se demontează toate punctele de montare temporare…</translation>
    </message>
</context>
<context>
    <name>CommandList</name>
    <message>
        <source>The commands use variables that are not defined. Missing variables are: %1.</source>
        <translation>Comenzile folosesc variabile care nu sunt definite. Lipsesc: %1.</translation>
    </message>
</context>
<context>
    <name>Config</name>
    <message>
        <source>The installation of %1 did not complete successfully.</source>
        <comment>@info</comment>
        <translation>Instalarea %1 nu s-a încheiat cu succes.</translation>
    </message>
    <message>
        <source>The installation of %1 is complete.</source>
        <comment>@info</comment>
        <translation>Instalarea %1 s-a încheiat.</translation>
    </message>
    <message>
        <source>Keyboard model has been set to %1&lt;br/&gt;.</source>
        <comment>@label, %1 is keyboard model, as in Apple Magic Keyboard</comment>
        <translation>Modelul tastaturii va fi %1.&lt;br/&gt;</translation>
    </message>
    <message>
        <source>Keyboard layout has been set to %1/%2.</source>
        <comment>@label, %1 is layout, %2 is layout variant</comment>
        <translation>Aranjamentul tastaturii va fi %1/%2.</translation>
    </message>
    <message>
        <source>Package Selection</source>
        <translation>Alegerea pachetelor</translation>
    </message>
    <message>
        <source>Please pick a product from the list. The selected product will be installed.</source>
        <translation>Alege un produs din listă. Produsul ales va fi instalat.</translation>
    </message>
    <message>
        <source>Packages</source>
        <translation>Pachete</translation>
    </message>
    <message>
        <source>Install option: &lt;strong&gt;%1&lt;/strong&gt;</source>
        <translation>De instalat în plus: &lt;strong&gt;%1&lt;/strong&gt;</translation>
    </message>
    <message>
        <source>None</source>
        <translation>nimic</translation>
    </message>
    <message>
        <source>This is an overview of what will happen once you start the install procedure.</source>
        <translation>Verifică ce urmează să se întâmple după ce pornești instalarea.</translation>
    </message>
    <message>
        <source>Your username must start with a lowercase letter or underscore.</source>
        <translation>Numele de utilizator trebuie să înceapă cu o literă mică sau cu liniuță jos (_).</translation>
    </message>
    <message>
        <source>'%1' is not allowed as username.</source>
        <translation>„%1” nu poate fi folosit ca nume de utilizator.</translation>
    </message>
    <message>
        <source>'%1' is not allowed as hostname.</source>
        <translation>„%1” nu poate fi folosit ca nume de calculator.</translation>
    </message>
    <message>
        <source>Only lowercase letters, numbers, underscore and hyphen are allowed.</source>
        <translation>Poți folosi doar litere mici, cifre, liniuță jos (_) și cratimă.</translation>
    </message>
    <message>
        <source>Only letters, numbers, underscore and hyphen are allowed.</source>
        <translation>Poți folosi doar litere, cifre, liniuță jos (_) și cratimă.</translation>
    </message>
    <message>
        <source>Your hostname is too short.</source>
        <translation>Numele calculatorului este prea scurt.</translation>
    </message>
    <message>
        <source>Your hostname is too long.</source>
        <translation>Numele calculatorului este prea lung.</translation>
    </message>
    <message>
        <source>OK!</source>
        <translation>E bine!</translation>
    </message>
    <message>
        <source>This computer does not satisfy the minimum requirements for installing %1.&lt;br/&gt;Installation cannot continue.</source>
        <translation>Acest calculator nu îndeplinește cerințele minime pentru instalarea %1.&lt;br/&gt;Instalarea nu poate continua.</translation>
    </message>
    <message>
        <source>This computer does not satisfy some of the recommended requirements for installing %1.&lt;br/&gt;Installation can continue, but some features might be disabled.</source>
        <translation>Acest calculator nu îndeplinește unele dintre cerințele recomandate pentru %1.&lt;br/&gt;Instalarea poate continua, dar unele funcții ar putea lipsi.</translation>
    </message>
    <message>
        <source>This program will ask you some questions and set up %2 on your computer.</source>
        <translation>Acest program îți pune câteva întrebări și instalează %2 pe calculatorul tău.</translation>
    </message>
    <message>
        <source>&lt;h1&gt;Welcome to the Calamares installer for %1&lt;/h1&gt;</source>
        <translation>&lt;h1&gt;Instalează %1&lt;/h1&gt;</translation>
    </message>
    <message>
        <source>&lt;h1&gt;Welcome to the %1 installer&lt;/h1&gt;</source>
        <translation>&lt;h1&gt;Instalează %1&lt;/h1&gt;</translation>
    </message>
</context>
<context>
    <name>CreatePartitionDialog</name>
    <message>
        <source>Primar&amp;y</source>
        <translation>Prima&amp;ră</translation>
    </message>
    <message>
        <source>Label for the filesystem</source>
        <translation>Eticheta sistemului de fișiere</translation>
    </message>
    <message>
        <source>FS Label:</source>
        <translation>Etichetă:</translation>
    </message>
    <message>
        <source>Mountpoint must start with a &lt;tt&gt;/&lt;/tt&gt;.</source>
        <comment>@info</comment>
        <translation>Punctul de montare trebuie să înceapă cu &lt;tt&gt;/&lt;/tt&gt;.</translation>
    </message>
    <message>
        <source>Mountpoint already in use. Please select another one.</source>
        <comment>@info</comment>
        <translation>Punctul de montare este deja folosit. Alege altul.</translation>
    </message>
</context>
<context>
    <name>CreatePartitionJob</name>
    <message>
        <source>Create new %1MiB partition on %3 (%2) with entries %4</source>
        <comment>@title</comment>
        <translation>Creează o partiție nouă de %1MiB pe %3 (%2) cu intrările %4</translation>
    </message>
    <message>
        <source>Create new %1MiB partition on %3 (%2)</source>
        <comment>@title</comment>
        <translation>Creează o partiție nouă de %1MiB pe %3 (%2)</translation>
    </message>
    <message>
        <source>Create new %2MiB partition on %4 (%3) with file system %1</source>
        <comment>@title</comment>
        <translation>Creează o partiție nouă de %2MiB pe %4 (%3) cu sistemul de fișiere %1</translation>
    </message>
    <message>
        <source>Create new &lt;strong&gt;%1MiB&lt;/strong&gt; partition on &lt;strong&gt;%3&lt;/strong&gt; (%2) with entries &lt;em&gt;%4&lt;/em&gt;</source>
        <comment>@info</comment>
        <translation>Creează o partiție nouă de &lt;strong&gt;%1MiB&lt;/strong&gt; pe &lt;strong&gt;%3&lt;/strong&gt; (%2) cu intrările &lt;em&gt;%4&lt;/em&gt;</translation>
    </message>
    <message>
        <source>Create new &lt;strong&gt;%1MiB&lt;/strong&gt; partition on &lt;strong&gt;%3&lt;/strong&gt; (%2)</source>
        <comment>@info</comment>
        <translation>Creează o partiție nouă de &lt;strong&gt;%1MiB&lt;/strong&gt; pe &lt;strong&gt;%3&lt;/strong&gt; (%2)</translation>
    </message>
    <message>
        <source>Create new &lt;strong&gt;%2MiB&lt;/strong&gt; partition on &lt;strong&gt;%4&lt;/strong&gt; (%3) with file system &lt;strong&gt;%1&lt;/strong&gt;</source>
        <comment>@info</comment>
        <translation>Creează o partiție nouă de &lt;strong&gt;%2MiB&lt;/strong&gt; pe &lt;strong&gt;%4&lt;/strong&gt; (%3) cu sistemul de fișiere &lt;strong&gt;%1&lt;/strong&gt;</translation>
    </message>
    <message>
        <source>Creating new %1 partition on %2…</source>
        <comment>@status</comment>
        <translation>Se creează o partiție nouă %1 pe %2…</translation>
    </message>
</context>
<context>
    <name>CreatePartitionTableJob</name>
    <message>
        <source>Creating new %1 partition table on %2…</source>
        <comment>@status</comment>
        <translation>Se creează o tabelă de partiții nouă %1 pe %2…</translation>
    </message>
    <message>
        <source>Creating new &lt;strong&gt;%1&lt;/strong&gt; partition table on &lt;strong&gt;%2&lt;/strong&gt; (%3)…</source>
        <comment>@status</comment>
        <translation>Se creează o tabelă de partiții nouă &lt;strong&gt;%1&lt;/strong&gt; pe &lt;strong&gt;%2&lt;/strong&gt; (%3)…</translation>
    </message>
</context>
<context>
    <name>CreateUserJob</name>
    <message>
        <source>Create user &lt;strong&gt;%1&lt;/strong&gt;</source>
        <translation>Creează utilizatorul &lt;strong&gt;%1&lt;/strong&gt;</translation>
    </message>
    <message>
        <source>Creating user %1…</source>
        <comment>@status</comment>
        <translation>Se creează utilizatorul %1…</translation>
    </message>
    <message>
        <source>Preserving home directory…</source>
        <comment>@status</comment>
        <translation>Se păstrează dosarul personal…</translation>
    </message>
    <message>
        <source>Configuring user %1</source>
        <comment>@status</comment>
        <translation>Se configurează utilizatorul %1</translation>
    </message>
    <message>
        <source>Setting file permissions…</source>
        <comment>@status</comment>
        <translation>Se setează permisiunile fișierelor…</translation>
    </message>
</context>
<context>
    <name>CreateVolumeGroupDialog</name>
    <message>
        <source>Create Volume Group</source>
        <comment>@title</comment>
        <translation>Creează un grup de volume</translation>
    </message>
</context>
<context>
    <name>CreateVolumeGroupJob</name>
    <message>
        <source>Creating new volume group named %1…</source>
        <comment>@status</comment>
        <translation>Se creează grupul de volume %1…</translation>
    </message>
    <message>
        <source>Creating new volume group named &lt;strong&gt;%1&lt;/strong&gt;…</source>
        <comment>@status</comment>
        <translation>Se creează grupul de volume &lt;strong&gt;%1&lt;/strong&gt;…</translation>
    </message>
    <message>
        <source>The installer failed to create a volume group named '%1'.</source>
        <translation>Programul de instalare nu a putut crea grupul de volume „%1”.</translation>
    </message>
</context>
<context>
    <name>DeactivateVolumeGroupJob</name>
    <message>
        <source>Deactivating volume group named %1…</source>
        <comment>@status</comment>
        <translation>Se dezactivează grupul de volume %1…</translation>
    </message>
    <message>
        <source>Deactivating volume group named &lt;strong&gt;%1&lt;/strong&gt;…</source>
        <comment>@status</comment>
        <translation>Se dezactivează grupul de volume &lt;strong&gt;%1&lt;/strong&gt;…</translation>
    </message>
    <message>
        <source>The installer failed to deactivate a volume group named %1.</source>
        <translation>Programul de instalare nu a putut dezactiva grupul de volume %1.</translation>
    </message>
</context>
<context>
    <name>DeletePartitionJob</name>
    <message>
        <source>Deleting partition %1…</source>
        <comment>@status</comment>
        <translation>Se șterge partiția %1…</translation>
    </message>
    <message>
        <source>Deleting partition &lt;strong&gt;%1&lt;/strong&gt;…</source>
        <comment>@status</comment>
        <translation>Se șterge partiția &lt;strong&gt;%1&lt;/strong&gt;…</translation>
    </message>
</context>
<context>
    <name>EditExistingPartitionDialog</name>
    <message>
        <source>Con&amp;tent:</source>
        <translation>Con&amp;ținut:</translation>
    </message>
    <message>
        <source>Label for the filesystem</source>
        <translation>Eticheta sistemului de fișiere</translation>
    </message>
    <message>
        <source>FS Label:</source>
        <translation>Etichetă:</translation>
    </message>
    <message>
        <source>Passphrase for existing partition</source>
        <translation>Fraza secretă a partiției existente</translation>
    </message>
    <message>
        <source>Partition %1 could not be decrypted with the given passphrase.&lt;br/&gt;&lt;br/&gt;Edit the partition again and give the correct passphrase or delete and create a new encrypted partition.</source>
        <translation>Partiția %1 nu a putut fi decriptată cu fraza secretă dată.&lt;br/&gt;&lt;br/&gt;Editează din nou partiția și scrie fraza corectă sau șterge partiția și creează una criptată nouă.</translation>
    </message>
</context>
<context>
    <name>EncryptWidget</name>
    <message>
        <source>En&amp;crypt system</source>
        <translation>&amp;Criptează sistemul</translation>
    </message>
    <message>
        <source>Your system does not seem to support encryption well enough to encrypt the entire system. You may enable encryption, but performance may suffer.</source>
        <translation>Acest calculator nu pare potrivit pentru criptarea întregului sistem. O poți activa, dar sistemul ar putea fi mai lent.</translation>
    </message>
    <message>
        <source>Password must be a minimum of %1 characters.</source>
        <comment>@tooltip</comment>
        <translation>Parola trebuie să aibă cel puțin %1 caractere.</translation>
    </message>
    <message>
        <source>Please enter the same passphrase in both boxes.</source>
        <comment>@tooltip</comment>
        <translation>Scrie aceeași frază secretă în ambele căsuțe.</translation>
    </message>
</context>
<context>
    <name>ErrorDialog</name>
    <message>
        <source>Details:</source>
        <translation>Detalii:</translation>
    </message>
    <message>
        <source>Would you like to paste the install log to the web?</source>
        <translation>Vrei să publici jurnalul de instalare pe web?</translation>
    </message>
</context>
<context>
    <name>FillGlobalStorageJob</name>
    <message>
        <source>Install %1 on &lt;strong&gt;new&lt;/strong&gt; %2 system partition with features &lt;em&gt;%3&lt;/em&gt;</source>
        <comment>@info</comment>
        <translation>Instalează %1 pe o &lt;strong&gt;nouă&lt;/strong&gt; partiție de sistem %2 cu opțiunile &lt;em&gt;%3&lt;/em&gt;</translation>
    </message>
    <message>
        <source>Install %1 on &lt;strong&gt;new&lt;/strong&gt; %2 system partition</source>
        <comment>@info</comment>
        <translation>Instalează %1 pe o &lt;strong&gt;nouă&lt;/strong&gt; partiție de sistem %2</translation>
    </message>
    <message>
        <source>Set up &lt;strong&gt;new&lt;/strong&gt; %2 partition with mount point &lt;strong&gt;%1&lt;/strong&gt; and features &lt;em&gt;%3&lt;/em&gt;</source>
        <comment>@info</comment>
        <translation>Configurează o &lt;strong&gt;nouă&lt;/strong&gt; partiție %2 cu punctul de montare &lt;strong&gt;%1&lt;/strong&gt; și opțiunile &lt;em&gt;%3&lt;/em&gt;</translation>
    </message>
    <message>
        <source>Set up &lt;strong&gt;new&lt;/strong&gt; %2 partition with mount point &lt;strong&gt;%1&lt;/strong&gt;%3</source>
        <comment>@info</comment>
        <translation>Configurează o &lt;strong&gt;nouă&lt;/strong&gt; partiție %2 cu punctul de montare &lt;strong&gt;%1&lt;/strong&gt;%3</translation>
    </message>
    <message>
        <source>Install %2 on %3 system partition &lt;strong&gt;%1&lt;/strong&gt; with features &lt;em&gt;%4&lt;/em&gt;</source>
        <comment>@info</comment>
        <translation>Instalează %2 pe partiția de sistem %3 &lt;strong&gt;%1&lt;/strong&gt; cu opțiunile &lt;em&gt;%4&lt;/em&gt;</translation>
    </message>
    <message>
        <source>Install %2 on %3 system partition &lt;strong&gt;%1&lt;/strong&gt;</source>
        <comment>@info</comment>
        <translation>Instalează %2 pe partiția de sistem %3 &lt;strong&gt;%1&lt;/strong&gt;</translation>
    </message>
    <message>
        <source>Set up %3 partition &lt;strong&gt;%1&lt;/strong&gt; with mount point &lt;strong&gt;%2&lt;/strong&gt; and features &lt;em&gt;%4&lt;/em&gt;</source>
        <comment>@info</comment>
        <translation>Configurează partiția %3 &lt;strong&gt;%1&lt;/strong&gt; cu punctul de montare &lt;strong&gt;%2&lt;/strong&gt; și opțiunile &lt;em&gt;%4&lt;/em&gt;</translation>
    </message>
    <message>
        <source>Set up %3 partition &lt;strong&gt;%1&lt;/strong&gt; with mount point &lt;strong&gt;%2&lt;/strong&gt;%4…</source>
        <comment>@info</comment>
        <translation>Configurează partiția %3 &lt;strong&gt;%1&lt;/strong&gt; cu punctul de montare &lt;strong&gt;%2&lt;/strong&gt;%4…</translation>
    </message>
    <message>
        <source>Install boot loader on &lt;strong&gt;%1&lt;/strong&gt;…</source>
        <comment>@info</comment>
        <translation>Instalează programul de pornire pe &lt;strong&gt;%1&lt;/strong&gt;…</translation>
    </message>
    <message>
        <source>Setting up mount points…</source>
        <comment>@status</comment>
        <translation>Se configurează punctele de montare…</translation>
    </message>
</context>
<context>
    <name>FinishedPage</name>
    <message>
        <source>&lt;h1&gt;All done.&lt;/h1&gt;&lt;br/&gt;%1 has been installed on your computer.&lt;br/&gt;You may now restart into your new system, or continue using the %2 Live environment.</source>
        <comment>@info</comment>
        <translation>&lt;h1&gt;Gata.&lt;/h1&gt;&lt;br/&gt;%1 a fost instalat pe calculatorul tău.&lt;br/&gt;Poți reporni acum în noul sistem sau poți folosi mai departe sesiunea live %2.</translation>
    </message>
    <message>
        <source>&lt;html&gt;&lt;head/&gt;&lt;body&gt;&lt;p&gt;When this box is checked, your system will restart immediately when you click on &lt;span style="font-style:italic;"&gt;Done&lt;/span&gt; or close the installer.&lt;/p&gt;&lt;/body&gt;&lt;/html&gt;</source>
        <comment>@tooltip</comment>
        <translation>&lt;html&gt;&lt;head/&gt;&lt;body&gt;&lt;p&gt;Dacă bifezi căsuța, calculatorul repornește imediat ce apeși &lt;span style="font-style:italic;"&gt;Gata&lt;/span&gt; sau închizi programul de instalare.&lt;/p&gt;&lt;/body&gt;&lt;/html&gt;</translation>
    </message>
    <message>
        <source>&lt;h1&gt;Installation Failed&lt;/h1&gt;&lt;br/&gt;%1 has not been installed on your computer.&lt;br/&gt;The error message was: %2.</source>
        <comment>@info, %1 is product name with version</comment>
        <translation>&lt;h1&gt;Instalarea a eșuat&lt;/h1&gt;&lt;br/&gt;%1 nu a fost instalat pe calculatorul tău.&lt;br/&gt;Mesajul de eroare: %2.</translation>
    </message>
</context>
<context>
    <name>FormatPartitionJob</name>
    <message>
        <source>Format partition %1 (file system: %2, size: %3 MiB) on %4</source>
        <comment>@title</comment>
        <translation>Formatează partiția %1 (sistem de fișiere: %2, mărime: %3 MiB) de pe %4</translation>
    </message>
    <message>
        <source>Format &lt;strong&gt;%3MiB&lt;/strong&gt; partition &lt;strong&gt;%1&lt;/strong&gt; with file system &lt;strong&gt;%2&lt;/strong&gt;</source>
        <comment>@info</comment>
        <translation>Formatează partiția &lt;strong&gt;%1&lt;/strong&gt; de &lt;strong&gt;%3MiB&lt;/strong&gt; cu sistemul de fișiere &lt;strong&gt;%2&lt;/strong&gt;</translation>
    </message>
    <message>
        <source>Formatting partition %1 with file system %2…</source>
        <comment>@status</comment>
        <translation>Se formatează partiția %1 cu sistemul de fișiere %2…</translation>
    </message>
</context>
<context>
    <name>GeneralRequirements</name>
    <message>
        <source>Please ensure the system has at least %1 GiB available drive space.</source>
        <translation>Calculatorul trebuie să aibă cel puțin %1 GiB de spațiu pe disc.</translation>
    </message>
    <message>
        <source>Available drive space is all of the hard disks and SSDs connected to the system.</source>
        <translation>Spațiul pe disc înseamnă toate hard diskurile și SSD-urile conectate la calculator.</translation>
    </message>
    <message>
        <source>There is not enough drive space. At least %1 GiB is required.</source>
        <translation>Nu este destul spațiu pe disc. Este nevoie de cel puțin %1 GiB.</translation>
    </message>
    <message>
        <source>has at least %1 GiB working memory</source>
        <translation>are cel puțin %1 GiB de memorie</translation>
    </message>
    <message>
        <source>The system does not have enough working memory. At least %1 GiB is required.</source>
        <translation>Calculatorul nu are destulă memorie. Este nevoie de cel puțin %1 GiB.</translation>
    </message>
    <message>
        <source>is running the installer as an administrator (root)</source>
        <translation>rulează programul de instalare ca administrator (root)</translation>
    </message>
    <message>
        <source>has a screen large enough to show the whole installer</source>
        <translation>are un ecran destul de mare pentru programul de instalare</translation>
    </message>
    <message>
        <source>The screen is too small to display the installer.</source>
        <translation>Ecranul este prea mic pentru programul de instalare.</translation>
    </message>
    <message>
        <source>The installer is not running with administrator rights.</source>
        <translation>Programul de instalare nu rulează cu drepturi de administrator.</translation>
    </message>
    <message>
        <source>The system is not plugged in to a power source.</source>
        <translation>Calculatorul nu este conectat la priză.</translation>
    </message>
    <message>
        <source>is plugged in to a power source</source>
        <translation>este conectat la priză</translation>
    </message>
    <message>
        <source>The system is not connected to the Internet.</source>
        <translation>Nu am găsit conexiunea la internet. Poți instala și așa, dar fără aplicațiile și desktopul în plus.</translation>
    </message>
</context>
<context>
    <name>InitramfsJob</name>
    <message>
        <source>Creating initramfs…</source>
        <comment>@status</comment>
        <translation>Se creează initramfs…</translation>
    </message>
</context>
<context>
    <name>LCLocaleDialog</name>
    <message>
        <source>System Locale Setting</source>
        <comment>@title</comment>
        <translation>Limba și formatele sistemului</translation>
    </message>
    <message>
        <source>&amp;OK</source>
        <comment>@button</comment>
        <translation>&amp;OK</translation>
    </message>
    <message>
        <source>The system locale setting affects the language and character set for some command line user interface elements.&lt;br/&gt;The current setting is &lt;strong&gt;%1&lt;/strong&gt;.</source>
        <comment>@info</comment>
        <translation>Setarea alege limba și setul de caractere pentru unele elemente din linia de comandă.&lt;br/&gt;Acum este &lt;strong&gt;%1&lt;/strong&gt;.</translation>
    </message>
</context>
<context>
    <name>LocalePage</name>
    <message>
        <source>&amp;Change…</source>
        <comment>@button</comment>
        <translation>&amp;Schimbă…</translation>
    </message>
</context>
<context>
    <name>MachineIdJob</name>
    <message>
        <source>No root mount point is set for MachineId.</source>
        <translation>Nu este setat niciun punct de montare rădăcină pentru MachineId.</translation>
    </message>
    <message>
        <source>File not found</source>
        <translation>Fișierul nu a fost găsit</translation>
    </message>
    <message>
        <source>Path &lt;pre&gt;%1&lt;/pre&gt; must be an absolute path.</source>
        <translation>Calea &lt;pre&gt;%1&lt;/pre&gt; trebuie să fie absolută.</translation>
    </message>
    <message>
        <source>Could not create new random file &lt;pre&gt;%1&lt;/pre&gt;.</source>
        <translation>Nu s-a putut crea fișierul aleator &lt;pre&gt;%1&lt;/pre&gt;.</translation>
    </message>
</context>
<context>
    <name>PackageChooserPage</name>
    <message>
        <source>Product Name</source>
        <translation>Numele produsului</translation>
    </message>
    <message>
        <source>Long Product Description</source>
        <translation>Descrierea produsului</translation>
    </message>
    <message>
        <source>Package Selection</source>
        <translation>Alegerea pachetelor</translation>
    </message>
    <message>
        <source>Please pick a product from the list. The selected product will be installed.</source>
        <translation>Alege un produs din listă. Produsul ales va fi instalat.</translation>
    </message>
</context>
<context>
    <name>Page_Keyboard</name>
    <message>
        <source>Keyboard model:</source>
        <translation>Modelul tastaturii:</translation>
    </message>
    <message>
        <source>Switch Keyboard:</source>
        <translation>Schimbare tastatură:</translation>
    </message>
    <message>
        <source>Type here to test your keyboard</source>
        <translation>Scrie aici ca să probezi</translation>
    </message>
</context>
<context>
    <name>Page_UserSetup</name>
    <message>
        <source>login</source>
        <translation>nume de utilizator</translation>
    </message>
    <message>
        <source>Require strong passwords.</source>
        <translation>Cere o parolă puternică.</translation>
    </message>
    <message>
        <source>What is your name?</source>
        <translation>Cum te numești?</translation>
    </message>
    <message>
        <source>Your Full Name</source>
        <translation>Numele complet</translation>
    </message>
    <message>
        <source>What name do you want to use to log in?</source>
        <translation>Cu ce nume vrei să te autentifici?</translation>
    </message>
    <message>
        <source>What is the name of this computer?</source>
        <translation>Cum se numește calculatorul?</translation>
    </message>
    <message>
        <source>Computer Name</source>
        <translation>Numele calculatorului</translation>
    </message>
    <message>
        <source>&lt;small&gt;This name will be used if you make the computer visible to others on a network.&lt;/small&gt;</source>
        <translation>&lt;small&gt;Numele este folosit dacă faci calculatorul vizibil altora în rețea.&lt;/small&gt;</translation>
    </message>
    <message>
        <source>Choose a password to keep your account safe.</source>
        <translation>Alege o parolă pentru contul tău.</translation>
    </message>
    <message>
        <source>Repeat Password</source>
        <translation>Repetă parola</translation>
    </message>
    <message>
        <source>&lt;small&gt;Enter the same password twice, so that it can be checked for typing errors. A good password will contain a mixture of letters, numbers and punctuation, should be at least eight characters long, and should be changed at regular intervals.&lt;/small&gt;</source>
        <translation>&lt;small&gt;Scrie parola de două ori, ca să verificăm greșelile de tastare. O parolă bună are cel puțin opt caractere și amestecă litere, cifre și semne de punctuație.&lt;/small&gt;</translation>
    </message>
</context>
<context>
    <name>PartitionModel</name>
    <message>
        <source>New Partition</source>
        <comment>@title</comment>
        <translation>Partiție nouă</translation>
    </message>
    <message>
        <source>File System Label</source>
        <comment>@title</comment>
        <translation>Etichetă</translation>
    </message>
</context>
<context>
    <name>PartitionPage</name>
    <message>
        <source>Cre&amp;ate</source>
        <translation>Cree&amp;ază</translation>
    </message>
    <message>
        <source>New Volume Group</source>
        <translation>Grup de volume nou</translation>
    </message>
    <message>
        <source>Resize Volume Group</source>
        <translation>Redimensionează grupul de volume</translation>
    </message>
    <message>
        <source>Deactivate Volume Group</source>
        <translation>Dezactivează grupul de volume</translation>
    </message>
    <message>
        <source>Remove Volume Group</source>
        <translation>Elimină grupul de volume</translation>
    </message>
    <message>
        <source>I&amp;nstall boot loader on:</source>
        <translation>I&amp;nstalează programul de pornire pe:</translation>
    </message>
    <message>
        <source>&amp;Revert All Changes</source>
        <translation>&amp;Renunță la toate modificările</translation>
    </message>
    <message>
        <source>Can not create new partition</source>
        <translation>Partiția nouă nu poate fi creată</translation>
    </message>
    <message>
        <source>The partition table on %1 already has %2 primary partitions, and no more can be added. Please remove one primary partition and add an extended partition, instead.</source>
        <translation>Tabela de partiții de pe %1 are deja %2 partiții primare și nu mai încap altele. Șterge o partiție primară și adaugă în locul ei o partiție extinsă.</translation>
    </message>
    <message>
        <source>Are you sure you want to create a new partition table on %1?</source>
        <translation>Sigur vrei să creezi o tabelă de partiții nouă pe %1?</translation>
    </message>
</context>
<context>
    <name>PartitionViewStep</name>
    <message>
        <source>Gathering system information…</source>
        <comment>@status</comment>
        <translation>Se adună informații despre sistem…</translation>
    </message>
    <message>
        <source>&lt;strong&gt;Erase&lt;/strong&gt; disk and install %1</source>
        <comment>@label</comment>
        <translation>&lt;strong&gt;Șterge&lt;/strong&gt; discul și instalează %1</translation>
    </message>
    <message>
        <source>&lt;strong&gt;Replace&lt;/strong&gt; a partition with %1</source>
        <comment>@label</comment>
        <translation>&lt;strong&gt;Înlocuiește&lt;/strong&gt; o partiție cu %1</translation>
    </message>
    <message>
        <source>&lt;strong&gt;Manual&lt;/strong&gt; partitioning on disk &lt;strong&gt;%1&lt;/strong&gt; (%2)</source>
        <comment>@info</comment>
        <translation>Partiționare &lt;strong&gt;manuală&lt;/strong&gt; pe discul &lt;strong&gt;%1&lt;/strong&gt; (%2)</translation>
    </message>
    <message>
        <source>&lt;strong&gt;Erase&lt;/strong&gt; disk &lt;strong&gt;%2&lt;/strong&gt; (%3) and install %1</source>
        <comment>@info</comment>
        <translation>&lt;strong&gt;Șterge&lt;/strong&gt; discul &lt;strong&gt;%2&lt;/strong&gt; (%3) și instalează %1</translation>
    </message>
    <message>
        <source>&lt;strong&gt;Replace&lt;/strong&gt; a partition on disk &lt;strong&gt;%2&lt;/strong&gt; (%3) with %1</source>
        <comment>@info</comment>
        <translation>&lt;strong&gt;Înlocuiește&lt;/strong&gt; o partiție de pe discul &lt;strong&gt;%2&lt;/strong&gt; (%3) cu %1</translation>
    </message>
    <message>
        <source>Install %1 &lt;strong&gt;alongside&lt;/strong&gt; another operating system on disk &lt;strong&gt;%2&lt;/strong&gt; (%3)</source>
        <comment>@info</comment>
        <translation>Instalează %1 &lt;strong&gt;alături&lt;/strong&gt; de alt sistem de operare pe discul &lt;strong&gt;%2&lt;/strong&gt; (%3)</translation>
    </message>
    <message>
        <source>Install %1 &lt;strong&gt;alongside&lt;/strong&gt; another operating system</source>
        <comment>@label</comment>
        <translation>Instalează %1 &lt;strong&gt;alături&lt;/strong&gt; de alt sistem de operare</translation>
    </message>
    <message>
        <source>&lt;strong&gt;Manual&lt;/strong&gt; partitioning</source>
        <comment>@label</comment>
        <translation>Partiționare &lt;strong&gt;manuală&lt;/strong&gt;</translation>
    </message>
    <message>
        <source>An EFI system partition is necessary to start %1.&lt;br/&gt;&lt;br/&gt;To configure an EFI system partition, go back and select or create a suitable filesystem.</source>
        <translation>%1 are nevoie de o partiție de sistem EFI ca să pornească.&lt;br/&gt;&lt;br/&gt;Mergi înapoi și alege sau creează un sistem de fișiere potrivit.</translation>
    </message>
    <message>
        <source>An EFI system partition is necessary to start %1.&lt;br/&gt;&lt;br/&gt;The EFI system partition does not meet recommendations. It is recommended to go back and select or create a suitable filesystem.</source>
        <translation>%1 are nevoie de o partiție de sistem EFI ca să pornească.&lt;br/&gt;&lt;br/&gt;Partiția aleasă nu respectă recomandările. Îți recomandăm să mergi înapoi și să alegi sau să creezi un sistem de fișiere potrivit.</translation>
    </message>
    <message>
        <source>No EFI system partition configured</source>
        <translation>Nu este configurată nicio partiție de sistem EFI</translation>
    </message>
    <message>
        <source>The filesystem must be mounted on &lt;strong&gt;%1&lt;/strong&gt;.</source>
        <translation>Sistemul de fișiere trebuie montat în &lt;strong&gt;%1&lt;/strong&gt;.</translation>
    </message>
    <message>
        <source>The filesystem must have type FAT32.</source>
        <translation>Sistemul de fișiere trebuie să fie de tip FAT32.</translation>
    </message>
    <message>
        <source>The filesystem must have flag &lt;strong&gt;%1&lt;/strong&gt; set.</source>
        <translation>Sistemul de fișiere trebuie să aibă marcajul &lt;strong&gt;%1&lt;/strong&gt;.</translation>
    </message>
    <message>
        <source>The filesystem must be at least %1 MiB in size.</source>
        <translation>Sistemul de fișiere trebuie să aibă cel puțin %1 MiB.</translation>
    </message>
    <message>
        <source>The minimum recommended size for the filesystem is %1 MiB.</source>
        <translation>Mărimea minimă recomandată este de %1 MiB.</translation>
    </message>
    <message>
        <source>You can continue without setting up an EFI system partition but your system may fail to start.</source>
        <translation>Poți continua fără partiția de sistem EFI, dar este posibil ca sistemul să nu pornească.</translation>
    </message>
    <message>
        <source>You can continue with this EFI system partition configuration but your system may fail to start.</source>
        <translation>Poți continua cu această partiție de sistem EFI, dar este posibil ca sistemul să nu pornească.</translation>
    </message>
    <message>
        <source>EFI system partition configured incorrectly</source>
        <translation>Partiția de sistem EFI este configurată greșit</translation>
    </message>
    <message>
        <source>EFI system partition recommendation</source>
        <translation>Recomandare pentru partiția de sistem EFI</translation>
    </message>
    <message>
        <source>Option to use GPT on BIOS</source>
        <translation>Poți folosi GPT pe BIOS</translation>
    </message>
    <message>
        <source>A GPT partition table is the best option for all systems. This installer supports such a setup for BIOS systems too.&lt;br/&gt;&lt;br/&gt;To configure a GPT partition table on BIOS, (if not done so already) go back and set the partition table to GPT, next create a 8 MB unformatted partition with the &lt;strong&gt;%2&lt;/strong&gt; flag enabled.&lt;br/&gt;&lt;br/&gt;An unformatted 8 MB partition is necessary to start %1 on a BIOS system with GPT.</source>
        <translation>O tabelă de partiții GPT este cea mai bună alegere pentru orice sistem. Programul de instalare o poate folosi și pe sisteme BIOS.&lt;br/&gt;&lt;br/&gt;Ca să folosești GPT pe BIOS (dacă nu ai făcut-o deja), mergi înapoi, alege tabela de partiții GPT, apoi creează o partiție neformatată de 8 MB cu marcajul &lt;strong&gt;%2&lt;/strong&gt;.&lt;br/&gt;&lt;br/&gt;Partiția neformatată de 8 MB este necesară ca %1 să pornească pe un sistem BIOS cu GPT.</translation>
    </message>
    <message>
        <source>has at least one disk device available.</source>
        <translation>are cel puțin un disc disponibil.</translation>
    </message>
    <message>
        <source>There are no partitions to install on.</source>
        <translation>Nu există nicio partiție pe care se poate instala.</translation>
    </message>
</context>
<context>
    <name>QObject</name>
    <message>
        <source>Directory not found</source>
        <translation>Dosarul nu a fost găsit</translation>
    </message>
    <message>
        <source>Could not create new random file &lt;pre&gt;%1&lt;/pre&gt;.</source>
        <translation>Nu s-a putut crea fișierul aleator &lt;pre&gt;%1&lt;/pre&gt;.</translation>
    </message>
    <message>
        <source>No product</source>
        <translation>Niciun produs</translation>
    </message>
    <message>
        <source>No description provided.</source>
        <translation>Fără descriere.</translation>
    </message>
    <message>
        <source>(no mount point)</source>
        <translation>(fără punct de montare)</translation>
    </message>
    <message>
        <source>Africa</source>
        <comment>tz_regions</comment>
        <translation>Africa</translation>
    </message>
    <message>
        <source>America</source>
        <comment>tz_regions</comment>
        <translation>America</translation>
    </message>
    <message>
        <source>Antarctica</source>
        <comment>tz_regions</comment>
        <translation>Antarctica</translation>
    </message>
    <message>
        <source>Arctic</source>
        <comment>tz_regions</comment>
        <translation>Zona arctică</translation>
    </message>
    <message>
        <source>Asia</source>
        <comment>tz_regions</comment>
        <translation>Asia</translation>
    </message>
    <message>
        <source>Atlantic</source>
        <comment>tz_regions</comment>
        <translation>Atlantic</translation>
    </message>
    <message>
        <source>Australia</source>
        <comment>tz_regions</comment>
        <translation>Australia</translation>
    </message>
    <message>
        <source>Europe</source>
        <comment>tz_regions</comment>
        <translation>Europa</translation>
    </message>
    <message>
        <source>Indian</source>
        <comment>tz_regions</comment>
        <translation>Oceanul Indian</translation>
    </message>
    <message>
        <source>Pacific</source>
        <comment>tz_regions</comment>
        <translation>Pacific</translation>
    </message>
    <message>
        <source>Bucharest</source>
        <comment>tz_names</comment>
        <translation>București</translation>
    </message>
    <message>
        <source>Chisinau</source>
        <comment>tz_names</comment>
        <translation>Chișinău</translation>
    </message>
    <message>
        <source>Budapest</source>
        <comment>tz_names</comment>
        <translation>Budapesta</translation>
    </message>
    <message>
        <source>Belgrade</source>
        <comment>tz_names</comment>
        <translation>Belgrad</translation>
    </message>
    <message>
        <source>Vienna</source>
        <comment>tz_names</comment>
        <translation>Viena</translation>
    </message>
    <message>
        <source>Berlin</source>
        <comment>tz_names</comment>
        <translation>Berlin</translation>
    </message>
    <message>
        <source>Rome</source>
        <comment>tz_names</comment>
        <translation>Roma</translation>
    </message>
    <message>
        <source>Paris</source>
        <comment>tz_names</comment>
        <translation>Paris</translation>
    </message>
    <message>
        <source>London</source>
        <comment>tz_names</comment>
        <translation>Londra</translation>
    </message>
    <message>
        <source>Athens</source>
        <comment>tz_names</comment>
        <translation>Atena</translation>
    </message>
    <message>
        <source>Istanbul</source>
        <comment>tz_names</comment>
        <translation>Istanbul</translation>
    </message>
    <message>
        <source>Warsaw</source>
        <comment>tz_names</comment>
        <translation>Varșovia</translation>
    </message>
    <message>
        <source>Prague</source>
        <comment>tz_names</comment>
        <translation>Praga</translation>
    </message>
    <message>
        <source>Moscow</source>
        <comment>tz_names</comment>
        <translation>Moscova</translation>
    </message>
    <message>
        <source>Brussels</source>
        <comment>tz_names</comment>
        <translation>Bruxelles</translation>
    </message>
    <message>
        <source>Lisbon</source>
        <comment>tz_names</comment>
        <translation>Lisabona</translation>
    </message>
    <message>
        <source>Copenhagen</source>
        <comment>tz_names</comment>
        <translation>Copenhaga</translation>
    </message>
    <message>
        <source>Dublin</source>
        <comment>tz_names</comment>
        <translation>Dublin</translation>
    </message>
    <message>
        <source>Zurich</source>
        <comment>tz_names</comment>
        <translation>Zürich</translation>
    </message>
    <message>
        <source>Kiev</source>
        <comment>tz_names</comment>
        <translation>Kiev</translation>
    </message>
</context>
<context>
    <name>RemoveVolumeGroupJob</name>
    <message>
        <source>Removing Volume Group named %1…</source>
        <comment>@status</comment>
        <translation>Se elimină grupul de volume %1…</translation>
    </message>
    <message>
        <source>Removing Volume Group named &lt;strong&gt;%1&lt;/strong&gt;…</source>
        <comment>@status</comment>
        <translation>Se elimină grupul de volume &lt;strong&gt;%1&lt;/strong&gt;…</translation>
    </message>
    <message>
        <source>The installer failed to remove a volume group named '%1'.</source>
        <translation>Programul de instalare nu a putut elimina grupul de volume „%1”.</translation>
    </message>
</context>
<context>
    <name>ResizePartitionJob</name>
    <message>
        <source>Resize partition %1</source>
        <comment>@title</comment>
        <translation>Redimensionează partiția %1</translation>
    </message>
    <message>
        <source>Resize &lt;strong&gt;%2MiB&lt;/strong&gt; partition &lt;strong&gt;%1&lt;/strong&gt; to &lt;strong&gt;%3MiB&lt;/strong&gt;</source>
        <comment>@info</comment>
        <translation>Redimensionează partiția &lt;strong&gt;%1&lt;/strong&gt; de la &lt;strong&gt;%2MiB&lt;/strong&gt; la &lt;strong&gt;%3MiB&lt;/strong&gt;</translation>
    </message>
    <message>
        <source>Resizing %2MiB partition %1 to %3MiB…</source>
        <comment>@status</comment>
        <translation>Se redimensionează partiția %1 de la %2MiB la %3MiB…</translation>
    </message>
</context>
<context>
    <name>ResizeVolumeGroupDialog</name>
    <message>
        <source>Resize Volume Group</source>
        <comment>@title</comment>
        <translation>Redimensionează grupul de volume</translation>
    </message>
</context>
<context>
    <name>ResizeVolumeGroupJob</name>
    <message>
        <source>Resize volume group named %1 from %2 to %3</source>
        <comment>@title</comment>
        <translation>Redimensionează grupul de volume %1 de la %2 la %3</translation>
    </message>
    <message>
        <source>Resize volume group named &lt;strong&gt;%1&lt;/strong&gt; from &lt;strong&gt;%2&lt;/strong&gt; to &lt;strong&gt;%3&lt;/strong&gt;</source>
        <comment>@info</comment>
        <translation>Redimensionează grupul de volume &lt;strong&gt;%1&lt;/strong&gt; de la &lt;strong&gt;%2&lt;/strong&gt; la &lt;strong&gt;%3&lt;/strong&gt;</translation>
    </message>
    <message>
        <source>Resizing volume group named %1 from %2 to %3…</source>
        <comment>@status</comment>
        <translation>Se redimensionează grupul de volume %1 de la %2 la %3…</translation>
    </message>
    <message>
        <source>The installer failed to resize a volume group named '%1'.</source>
        <translation>Programul de instalare nu a putut redimensiona grupul de volume „%1”.</translation>
    </message>
</context>
<context>
    <name>ResultsListWidget</name>
    <message>
        <source>Checking requirements again in a few seconds ...</source>
        <translation>Cerințele sunt verificate din nou peste câteva secunde…</translation>
    </message>
</context>
<context>
    <name>ScanningDialog</name>
    <message>
        <source>Scanning storage devices…</source>
        <comment>@status</comment>
        <translation>Se caută discurile…</translation>
    </message>
    <message>
        <source>Partitioning…</source>
        <comment>@status</comment>
        <translation>Se partiționează…</translation>
    </message>
</context>
<context>
    <name>SetHostNameJob</name>
    <message>
        <source>Setting hostname %1…</source>
        <comment>@status</comment>
        <translation>Se setează numele calculatorului: %1…</translation>
    </message>
</context>
<context>
    <name>SetKeyboardLayoutJob</name>
    <message>
        <source>Setting keyboard model to %1, layout as %2-%3…</source>
        <comment>@status, %1 model, %2 layout, %3 variant</comment>
        <translation>Se setează modelul tastaturii la %1, cu aranjamentul %2-%3…</translation>
    </message>
</context>
<context>
    <name>SetPartFlagsJob</name>
    <message>
        <source>Set flags on partition %1</source>
        <comment>@title</comment>
        <translation>Setează marcajele partiției %1</translation>
    </message>
    <message>
        <source>Set flags on %1MiB %2 partition</source>
        <comment>@title</comment>
        <translation>Setează marcajele partiției %2 de %1MiB</translation>
    </message>
    <message>
        <source>Set flags on new partition</source>
        <comment>@title</comment>
        <translation>Setează marcajele partiției noi</translation>
    </message>
    <message>
        <source>Clear flags on partition &lt;strong&gt;%1&lt;/strong&gt;</source>
        <comment>@info</comment>
        <translation>Șterge marcajele partiției &lt;strong&gt;%1&lt;/strong&gt;</translation>
    </message>
    <message>
        <source>Clear flags on %1MiB &lt;strong&gt;%2&lt;/strong&gt; partition</source>
        <comment>@info</comment>
        <translation>Șterge marcajele partiției &lt;strong&gt;%2&lt;/strong&gt; de %1MiB</translation>
    </message>
    <message>
        <source>Clear flags on new partition</source>
        <comment>@info</comment>
        <translation>Șterge marcajele partiției noi</translation>
    </message>
    <message>
        <source>Set flags on partition &lt;strong&gt;%1&lt;/strong&gt; to &lt;strong&gt;%2&lt;/strong&gt;</source>
        <comment>@info</comment>
        <translation>Setează marcajele partiției &lt;strong&gt;%1&lt;/strong&gt; la &lt;strong&gt;%2&lt;/strong&gt;</translation>
    </message>
    <message>
        <source>Set flags on %1MiB &lt;strong&gt;%2&lt;/strong&gt; partition to &lt;strong&gt;%3&lt;/strong&gt;</source>
        <comment>@info</comment>
        <translation>Setează marcajele partiției &lt;strong&gt;%2&lt;/strong&gt; de %1MiB la &lt;strong&gt;%3&lt;/strong&gt;</translation>
    </message>
    <message>
        <source>Set flags on new partition to &lt;strong&gt;%1&lt;/strong&gt;</source>
        <comment>@info</comment>
        <translation>Setează marcajele partiției noi la &lt;strong&gt;%1&lt;/strong&gt;</translation>
    </message>
    <message>
        <source>Clearing flags on partition &lt;strong&gt;%1&lt;/strong&gt;…</source>
        <comment>@status</comment>
        <translation>Se șterg marcajele partiției &lt;strong&gt;%1&lt;/strong&gt;…</translation>
    </message>
    <message>
        <source>Clearing flags on %1MiB &lt;strong&gt;%2&lt;/strong&gt; partition…</source>
        <comment>@status</comment>
        <translation>Se șterg marcajele partiției &lt;strong&gt;%2&lt;/strong&gt; de %1MiB…</translation>
    </message>
    <message>
        <source>Clearing flags on new partition…</source>
        <comment>@status</comment>
        <translation>Se șterg marcajele partiției noi…</translation>
    </message>
    <message>
        <source>Setting flags &lt;strong&gt;%2&lt;/strong&gt; on partition &lt;strong&gt;%1&lt;/strong&gt;…</source>
        <comment>@status</comment>
        <translation>Se setează marcajele &lt;strong&gt;%2&lt;/strong&gt; pe partiția &lt;strong&gt;%1&lt;/strong&gt;…</translation>
    </message>
    <message>
        <source>Setting flags &lt;strong&gt;%3&lt;/strong&gt; on %1MiB &lt;strong&gt;%2&lt;/strong&gt; partition…</source>
        <comment>@status</comment>
        <translation>Se setează marcajele &lt;strong&gt;%3&lt;/strong&gt; pe partiția &lt;strong&gt;%2&lt;/strong&gt; de %1MiB…</translation>
    </message>
    <message>
        <source>Setting flags &lt;strong&gt;%1&lt;/strong&gt; on new partition…</source>
        <comment>@status</comment>
        <translation>Se setează marcajele &lt;strong&gt;%1&lt;/strong&gt; pe partiția nouă…</translation>
    </message>
</context>
<context>
    <name>SetPasswordJob</name>
    <message>
        <source>Setting password for user %1…</source>
        <comment>@status</comment>
        <translation>Se setează parola utilizatorului %1…</translation>
    </message>
</context>
<context>
    <name>SetTimezoneJob</name>
    <message>
        <source>Setting timezone to %1/%2…</source>
        <comment>@status</comment>
        <translation>Se setează fusul orar la %1/%2…</translation>
    </message>
</context>
<context>
    <name>SetupGroupsJob</name>
    <message>
        <source>Preparing groups…</source>
        <comment>@status</comment>
        <translation>Se pregătesc grupurile…</translation>
    </message>
    <message>
        <source>Could not create groups in target system</source>
        <translation>Grupurile nu au putut fi create în sistemul nou</translation>
    </message>
    <message>
        <source>These groups are missing in the target system: %1</source>
        <translation>Aceste grupuri lipsesc din sistemul nou: %1</translation>
    </message>
</context>
<context>
    <name>SetupSudoJob</name>
    <message>
        <source>Configuring &lt;pre&gt;sudo&lt;/pre&gt; users…</source>
        <comment>@status</comment>
        <translation>Se configurează utilizatorii &lt;pre&gt;sudo&lt;/pre&gt;…</translation>
    </message>
</context>
<context>
    <name>ShellProcessJob</name>
    <message>
        <source>Running shell processes…</source>
        <comment>@status</comment>
        <translation>Se rulează ultimele comenzi…</translation>
    </message>
</context>
<context>
    <name>StandardButtons</name>
    <message>
        <source>&amp;OK</source>
        <translation>&amp;OK</translation>
    </message>
</context>
<context>
    <name>UmountJob</name>
    <message>
        <source>Unmounting file systems…</source>
        <comment>@status</comment>
        <translation>Se demontează sistemele de fișiere…</translation>
    </message>
    <message>
        <source>No target system available.</source>
        <translation>Sistemul nou nu este disponibil.</translation>
    </message>
    <message>
        <source>No rootMountPoint is set.</source>
        <translation>Nu este setat rootMountPoint.</translation>
    </message>
</context>
<context>
    <name>UsersPage</name>
    <message>
        <source>&lt;small&gt;If more than one person will use this computer, you can create multiple accounts after installation.&lt;/small&gt;</source>
        <translation>&lt;small&gt;Dacă mai multe persoane folosesc calculatorul, poți crea alte conturi după instalare.&lt;/small&gt;</translation>
    </message>
</context>
<context>
    <name>VolumeGroupBaseDialog</name>
    <message>
        <source>Create Volume Group</source>
        <translation>Creează un grup de volume</translation>
    </message>
    <message>
        <source>List of Physical Volumes</source>
        <translation>Lista volumelor fizice</translation>
    </message>
    <message>
        <source>Volume Group Name:</source>
        <translation>Numele grupului de volume:</translation>
    </message>
    <message>
        <source>Volume Group Type:</source>
        <translation>Tipul grupului de volume:</translation>
    </message>
    <message>
        <source>Physical Extent Size:</source>
        <translation>Mărimea unității fizice:</translation>
    </message>
    <message>
        <source>Total Size:</source>
        <translation>Mărime totală:</translation>
    </message>
    <message>
        <source>Used Size:</source>
        <translation>Mărime folosită:</translation>
    </message>
    <message>
        <source>Total Sectors:</source>
        <translation>Total sectoare:</translation>
    </message>
    <message>
        <source>Quantity of LVs:</source>
        <translation>Număr de volume logice:</translation>
    </message>
</context>
<context>
    <name>WelcomePage</name>
    <message>
        <source>Select application and system language</source>
        <translation>Alege limba programului și a sistemului</translation>
    </message>
    <message>
        <source>Open donations website</source>
        <translation>Deschide pagina de donații</translation>
    </message>
    <message>
        <source>&amp;Donate</source>
        <translation>&amp;Donează</translation>
    </message>
    <message>
        <source>Open help and support website</source>
        <translation>Deschide pagina de ajutor</translation>
    </message>
    <message>
        <source>Open issues and bug-tracking website</source>
        <translation>Deschide pagina cu probleme cunoscute</translation>
    </message>
    <message>
        <source>Open release notes website</source>
        <translation>Deschide notele versiunii</translation>
    </message>
    <message>
        <source>About %1 Installer</source>
        <comment>@title</comment>
        <translation>Despre programul de instalare %1</translation>
    </message>
    <message>
        <source>%1 Support</source>
        <comment>@action</comment>
        <translation>Ajutor %1</translation>
    </message>
</context>
<context>
    <name>WelcomeViewStep</name>
    <message>
        <source>Welcome</source>
        <comment>@title</comment>
        <translation>Bun venit</translation>
    </message>
</context>
<context>
    <name>calamares-sidebar</name>
    <message>
        <source>About</source>
        <translation>Despre</translation>
    </message>
    <message>
        <source>About</source>
        <comment>@button</comment>
        <translation>Despre</translation>
    </message>
    <message>
        <source>Show information about Calamares</source>
        <comment>@tooltip</comment>
        <translation>Arată informații despre Calamares</translation>
    </message>
</context>
</TS>

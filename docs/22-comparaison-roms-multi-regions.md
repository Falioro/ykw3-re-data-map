# 22 — Comparaison multi-régions : les 6 ROMs Yo-kai Watch 3 (EU EN/FR/DE/IT/ES + USA)

Cartographie comparative exhaustive des **6 dumps `.3ds` déchiffrés** (`4 294 967 296` o chacun, `NCCH0+0x18F = 0x04`) analysés avec [`tools/rom_diff.py`](../tools/rom_diff.py) et **REA v7.2.0** (`/reverse-engineer-anything`). Toutes les mesures structurées sont consignées dans [`data/skus.json`](../data/skus.json).

*(Aucune ROM, binaire `.code`, asset, clé ni chaîne secrète SKU de 16 o n'est reproduit ici — cf. [LEGAL.md](../LEGAL.md).)*

## 1. Tableau maître des 6 SKUs

| Champ | EU EN (`ALZP`) | EU FR (`ALZF`) | EU DE (`ALZD`) | EU IT (`ALZI`) | EU ES (`ALZS`) | USA EN (`ALZE`) |
|---|---|---|---|---|---|---|
| Product Code (`NCCH0+0x150`) | `CTR-P-ALZP` | `CTR-P-ALZF` | `CTR-P-ALZD` | `CTR-P-ALZI` | `CTR-P-ALZS` | `CTR-P-ALZE` |
| Title ID (`+0x108` / `+0x118`) | `00040000001D6800` | `00040000001D6900` | `00040000001D6A00` | `00040000001D6B00` | `00040000001D6C00` | `00040000001D6700` |
| Fin média utilisé | `0xD6B64000` | `0xD6D7C000` | `0xD6C08000` | `0xD6C91000` | `0xD6DD0000` | `0xD61EA000` |
| Partition 1 (Manuel) | `0x00550000` | `0x00550000` | `0x00550000` | `0x00550000` | `0x00550000` | `0x003C3000` |
| Partition 6 (Update N3DS) | `0x00B5F000` | `0x00B5F000` | `0x00B5F000` | `0x00B5F000` | `0x00B5F000` | `0x007A6000` |
| Partition 7 (Update) | `0x0270C000` | `0x0270C000` | `0x0270C000` | `0x0270C000` | `0x0270C000` | `0x022EC000` |
| `.text` / `.ro` / `.data` / `.bss` | `0x792730` / `0x6AC60` / `0x29250` / `0x5200C` | idem | idem | idem | idem | **`0x792720`** (`-0x10`) / `0x6AC60` / `0x29250` / `0x5200C` |
| `.code` compressé (ExeFS) | `4 912 340` o | `4 912 364` o | `4 912 360` o | `4 912 360` o | `4 912 360` o | `4 912 284` o |
| `.code` décompressé | `8 552 448` o (`0x828000`) | idem | idem | idem | idem | idem |
| SHA-256 `.code` décompressé | `DA2C294E...83D8B0` | `F24024A7...CE946` | `80E25D5E...BA7764` | `D2363F8F...8A544D` | `88BD5EE0...B9558F` | `D2CC4103...712A96` |
| SMDH `region_lockout @0x2018` | `0x0C` (EU+AU) | `0x0C` (EU+AU) | `0x0C` (EU+AU) | `0x0C` (EU+AU) | `0x0C` (EU+AU) | **`0x02` (USA)** |
| SMDH `eula_version @0x202C` | `1.1` | `1.1` | `1.1` | `1.1` | `1.1` | **`1.3`** |
| SMDH StreetPass CEC ID `@0x2034` | `0x001D6800` | `0x001D6800` | `0x001D6800` | `0x001D6800` | `0x001D6800` | **`0x001D6700`** |
| Classifications SMDH (`@0x2008`) | USK `0`, PEGI `7/6/7`, COB `7` | idem | idem | idem | idem | **ESRB `10` (E10+, `0x8A`)** |
| Diff `.code` vs `ALZP` | `0` o | `93` o (`26` plages) | `91` o (`26` plages) | `89` o (`30` plages) | `90` o (`27` plages) | `4 656 542` o (`549 589` plages) |
| `data/addresses.yml` (`.code`) | `116/116` exactes | `115/116` exactes | `115/116` exactes | `115/116` exactes | `115/116` exactes | `66` exactes + `50` décalées (`0` absente) |

- **Différence `icon.bin` (SMDH, `14 016` o) EU vs USA** : **exactement `9` octets** divergent sur tout le fichier :
  - `0x2009` (`ESRB`) : `0x00` → `0x8A` ;
  - `0x200B..0x200C` (`USK`, `PEGI_GEN`) : `0x80 0x87` → `0x00 0x00` ;
  - `0x200E..0x2010` (`PEGI_PRT`, `PEGI_BBFC`, `COB`) : `0x86 0x87 0x87` → `0x00 0x00 0x00` ;
  - `0x2018` (`region_lockout`) : `0x0C` → `0x02` ;
  - `0x202C` (`eula_version` mineure) : `0x01` → `0x03` ;
  - `0x2035` (`CEC ID` `@0x2034`) : `0x68` (`0x001D6800`) → `0x67` (`0x001D6700`).
- **`Plain Region` (`NCCH+0x190`, `1 024` o)** : **100 % bit-identique** sur les 6 SKUs (`D17AA499...72DB0`), déclarant `CTR_SDK-11_4_0_200_none`, `Firmware-02_50_8`, `PIA_4_10_0`, `NEX_3_10_0`, `NW4C_3_7_4_snd`, `QRDec_2_0_1`, `Mobiclip/Moflex 2_0_4`, `SaveDataSecureValue*` et `zlib`.
- **`Logo Region` (`NCCH+0x198`, `8 192` o)** : **100 % bit-identique** sur les 6 SKUs (`C8EB6B3C...6960F5`).
- **`banner.bin` (`304 896` o)** : `CTR-P-ALZP` (EU EN) et `CTR-P-ALZE` (USA) partagent exactement la même bannière (`E607871E...3F1BB51`) ; FR, DE, IT et ES disposent chacune de leur bannière localisée.

## 2. Preuves & clustering REA (`rea-agents` v7.2.0)

Chaque composant extrait (`exheader.bin`, `logo.bin`, `plain.bin`, `banner.bin`, `icon.bin`, `code_compressed.bin`, `code.bin`) a été inventorié et comparé via le serveur MCP `rea_rea` :

| SKU | `inspect_byte_entropy` (`code.bin`, parent) | `inspect_file_strings` (`0x54F8..0x5558`) | `inspect_artifact` (parent) |
|---|---|---|---|
| `CTR-P-ALZP` (EU EN) | `ev_9fba76070edff0acd9a5ad07ec83dea88705a2d0828eca0ec9f58b40753d6d81` (`6.2047`) | `ev_427e0fa228b7126e87dd84b9026a29637a9e3b1f6619078c829d6c77e5804f2b` | `ev_095c0d8b45ec53a4bebe8bcb660e6cd32f54c497fd336ba733dae138cf1a0e17` |
| `CTR-P-ALZF` (EU FR) | `ev_bdf78b4ab24a8e2581fbc6988f840bb169e57e31fa50c22607f63a1b92394258` (`6.2047`) | `ev_dd8bb131f382e305a23c022f8e7494695225baf3be36095d8cae68661cc168dd` | `ev_17e544c66502d2731d17289246f14b104965bb1cb0e9b016336088e3a6d64edc` |
| `CTR-P-ALZD` (EU DE) | `ev_517d6b555d83648a609bec549fc6f77c72e2ffadd8af3bbef8cc1cedc5a4c91b` (`6.2047`) | `ev_aad2513714082b497e84380fc3e833115b5ae81f02d340374c379625d736118e` | `ev_fb28b84f09ae2a1297c033dda4dedca76e0cce8ef05dbde3f89a479d8da56ab7` |
| `CTR-P-ALZI` (EU IT) | `ev_39f7234713699324cc1ce701c3aeb22783a5ad6504002c1b5d6d6291081f4e38` (`6.2047`) | `ev_58e363d3ecd15581774fbf451ea37e2568365d5fb86046b53276b93a1fe020d0` | `ev_4750ac3ba8d59ae9eb7f4ebe06e83233b8b94c97f340fe1397a0389a261daadf` |
| `CTR-P-ALZS` (EU ES) | `ev_ca5bee732ed914fc05d12219de469946c41f0012245e87f59a1f85ffe9c2ac59` (`6.2047`) | `ev_e9e719bae1bd57595a42017b7955fa683e7efebef8f321178fdae1e35f35e4d2` | `ev_d6f08116072034422115a1dc801c7d21d26ac9ab5b8a75b064acd603654e8739` |
| `CTR-P-ALZE` (USA EN) | `ev_c8613c61ebe7b22abce1736dcbf4a1d75d252996d1debf50e071fa96a06665bd` (`6.2047`) | `ev_ec213094d87c52f1b04c85e0bfa7bd150f8121d3b768a2272c7fabc5586e7a17` | `ev_b82a3417287e9e13e81db112f344b717e4b9bebbf9c412bd5c8be6493de23394` |

- **`cluster_artifacts` (6 SKUs)** — `ev_aa034e923055645de1f5d0b0c6da49c0134a4a231a1eaa98f31bc93ed69b86c9` :
  - **Partagés 6/6 (`shared_member_groups: 2`)** : `logo.bin` (`C8EB6B3C...`) et `plain.bin` (`D17AA499...`).
  - **Partagés partiellement (`partially_shared_member_groups: 2`)** :
    - `icon.bin` (`F29789D7...`) : **5/6** (tous les SKUs EU).
    - `banner.bin` (`E607871E...`) : **2/6** (`EU_EN_ALZP` + `US_EN_ALZE`).
  - **Membres uniques (`unique_members: 23`)** : `exheader.bin` (×6), `code_compressed.bin` (×6), `code.bin` (×6), `banner.bin` (×4 : FR/DE/IT/ES), `icon.bin` (×1 : US).
- **`compare_artifacts`** : `EU_EN vs FR` (`ev_2f441a5953176436fd7145482458c12a40a4fe91d19e2d16a9cb8c71f58ec0e9`, `3` inchangés / `5` modifiés) ; `EU_EN vs US` (`ev_266d704b79dee23e29eb0542c9b3a2db60ab60d7e7e57536f15d154d1dcad44f`, `3` inchangés / `5` modifiés).
- **Chaînes additionnelles REA** : `plain.bin` EU EN (`ev_8579f8786bfc0d38940af6f148169f79c5dbd3e1a6579e4b6841baddc030455c`), `plain.bin` US (`ev_7a8148f6b587f70b2a01c33453d3aa0e97973caf4474127a1b594503b75d1413`), `icon.bin` UTF-16LE EU EN (`ev_d4931bdafd317d40b4868fc8809087c3e73ab5dbec8821a3ffb2b5fdd951f12a`).
- **Limite provider natif Windows** : sous Windows, Ghidra P0 dans REA v7.2.0 rejette également un wrapper ELF ARM32 (`target_format_unsupported`, cf. [99-impasses.md](99-impasses.md)). Les instructions ARM32 divergentes ont donc été décodées directement en Python depuis les mots 32 bits LE.

## 3. Diff `.code` des 5 SKUs européens (`89..93` octets)

Tous les SKUs européens partagent exactement les mêmes segments `.text`/`.ro`/`.data`/`.bss` et ne divergent qu'aux mêmes plages précises :

| Plage / Adresse virtuelle | EN (`ALZP`) | FR (`ALZF`) | DE (`ALZD`) | IT (`ALZI`) | ES (`ALZS`) | Rôle prouvé |
|---|---|---|---|---|---|---|
| `11` octets bas du Title ID (`0x001050EC`, `0x0038CD9C`, `0x00527534`, `0x005427AC`, `0x00542FAC`, `0x005435C8`, `0x0059A380`, `0x0059A7D0`, `0x0074B0E0`, `0x0074B550`, `0x00762A58`) | `0x68` | `0x69` | `0x6A` | `0x6B` | `0x6C` | Octet bas de `0x001D6800..0x001D6C00` |
| `0x00105519..0x0010551A` | `en` | `fr` | `de` | `it` | `es` | `snd/product/yw_sound_<lang>.bcsar` |
| `0x00105536..0x00105537` | `en` | `fr` | `de` | `it` | `es` | `yw_lg_<lang>` |
| `0x0010C5F8` (`mov r0, #imm`) | `1` | `3` | `5` | `6` | `7` | Enum de langue interne |
| `0x00125C60` (`moveq r1, #imm`) | `1` | `3` | `5` | `6` | `7` | Enum de langue (chargeur localisé) |
| `0x00527434` (stub `0x00527420..0x00527443`) | `TID`×2 | `sub r2, r1, #1` | `sub r2, r1, #2` | `sub r2, r1, #3` | `sub r2, r1, #4` | Passe `(self_TID, ALZP_TID)` |
| `0x00527528..0x00527531` & `0x005276BC..0x005276C5` | `2671814724` | `1442189065` | `2045062271` | `1775510585` | `1049696608` | Identifiant numérique SKU (×2) |
| `0x008A7B76..0x008A7B85` & `0x008A7BBE..0x008A7BCD` | `<REDACTED_SKU_16B>` | `<REDACTED_SKU_16B>` | `<REDACTED_SKU_16B>` | `<REDACTED_SKU_16B>` | `<REDACTED_SKU_16B>` | Chaînes 16 o propres au SKU ([LEGAL.md](../LEGAL.md)) |

### Décodage ARM32 du stub `0x00527420..0x00527443`

- Sur **EN (`ALZP`)** et **USA (`ALZE`, `-0x10` à `0x00527410`)** : `ldr r0, =TID` puis stockage `{0, 0, sku_str_ptr, TID, TID}`.
- Sur **FR / DE / IT / ES** : `ldr r1, =self_TID` (`0x001D6900..0x001D6C00`), puis **`sub r2, r1, #k`** (`k = 1, 2, 3, 4` à `0x00527434`) et `stmia r3, {r0, r1, r2}`, stockant à la fois leur propre Title ID **et** `0x001D6800` (`CTR-P-ALZP`) — même constante partagée que `SMDH+0x2034` (`cec_id = 0x001D6800`).

**Compatibilité `data/addresses.yml` sur l'Europe** : `115/116` fenêtres strictement identiques (le seul écart est la chaîne `hardcoded_lang_yw_lg_en` à `0x00105530`). **100 % des adresses de code et de données** sont identiques sur les 5 SKUs européens.

## 4. Analyse approfondie EU (`CTR-P-ALZP`) vs USA (`CTR-P-ALZE`) dans `.code`

Bien que le binaire USA (`0x828000` o) ait été recompilé avec un `.text` plus court de **`-0x10` octets** (`0x792720` vs `0x792730`), le code et les données restent quasi identiques une fois les décalages par morceaux pris en compte :

| Plage virtuelle EU (`ALZP`) | Décalage EU → USA | Note |
|---|---|---|
| `0x00100000..0x001053F4` | `0` (`+0x00`) | CRT0, `prng.lcg_next`, `xs128_global_next_u32` alignés |
| `0x00105450..0x00112DB4` | `+4` (`+0x04`) | `yw_sound_en.bcsar` (`0x00105508`), `yw_lg_en` (`0x00105534`), `mov r0, #1` (`0x0010C5FC`) |
| `0x00112DD8..0x00379074` | `0` (`+0x00`) | `arc0_loader`, `arc0_find_file`, `ywcipher_*`, `mt19937_init`, `aes128_ccm_*` alignés |
| `0x0037914C..0x00521414` | `+48` (`+0x30`) | `exp_curve_calc`, `stat_calc_5stats`, Busters T (`hs_*`), `crank_a_kai_rng_load` |
| `0x0052156C..0x00521678` | `+12` (`+0x0C`) | `head_yw_str` (`0x00521678`) / `sdmyw3:` |
| `0x005216E4..0x00892720` | `-16` (`-0x10`) | `btl_*`, `save_game_manager`, `aes128_*`, `ywcipher_init`, `xs128_save_*`, tags `.text` |

*(Deux petites variations locales compensées sont présentes autour de `0x00104CA8..0x00105034`, `0x00378764..0x00378D20` et `0x00525158..0x00525208`.)*

### Décomposition exacte des mots 32 bits dans `.ro` et `.data` (EU vs USA)

| Segment | Identiques | Pointeurs `-0x10` | Pointeurs `+0x30` | Pointeurs `+0x04` | Autres différences |
|---|---:|---:|---:|---:|---|
| `.ro` (`438 272` o / `109 568` mots) | `101 060` | `7 820` | `661` | `17` | `10` mots : uniquement les 2 chaînes SKU 16 o (`0x008A7B76`, `0x008A7BBE`, caviardées) |
| `.data` (`172 032` o / `43 008` mots) | `40 688` | `1 947` | `372` | `0` | **`1` seul octet** : **`0x00905D5D`** = `0x01` (tous les 5 SKUs EU) vs `0x00` (USA) |

- **Verdict `data/addresses.yml` sur USA (`CTR-P-ALZE`)** : **`66` exactes à décalage `0`**, **`50` présentes aux décalages ci-dessus** (`0` introuvable sur `116` entrées dans l'image `.code`, `2` symboles `.bss` hors image). `data/addresses.yml` reste ancré sur `CTR-P-ALZP` ; l'identifiant numérique SKU USA à `0x00527518`/`0x005276AC` vaut `1666482247`, l'enum langue vaut `1`, et `0x00905D5D` encode un drapeau régional binaire (`0x01` EU / `0x00` US).

## 5. RomFS & archives `ARC0` sur les 6 SKUs

### Archive principale `/yw_a.fa` (`1 808 973 332` o, `8 033` dossiers / `53 128` fichiers)

- **5 SKUs européens** : **bit-à-bit identiques** (`SHA-256 = 24CF242ED62FBE8AF3D072FA4D872004BC231E6A455E9080A6A19F3C492333FC`).
- **USA (`CTR-P-ALZE`) vs EU** : même taille exacte (`1 808 973 332` o), SHA-256 global différent (`0C5C13D7...DAA3E168`), **MAIS les `53 128` fichiers internes sont 100 % bit-à-bit identiques**. Seuls **`16` octets d'en-tête à `ARC0+0x28..0x37`** diffèrent (`SHA-256` de ces 16 o : `E4D35B56...C3EA0` EU vs `E6EC7E75...72069` US ; ne correspondent à aucune des deux chaînes `.ro` caviardées).

### Archives localisées `/yw_lg_<lang>.fa`

| Archive | SKU | Taille (o) | Dossiers / Fichiers | SHA-256 | Validation `data/tables.json --strict` |
|---|---|---:|---:|---|---|
| `yw_lg_en.fa` | `ALZP` (EU) | `189 018 504` | `4 829` / `9 010` | `B9BB7524...6669B209` | `98/98` ✅ |
| `yw_lg_en.fa` | `ALZE` (US) | `189 018 504` | `4 829` / `9 010` | `A1F8C079...5D7A812F` | `98/98` ✅ (contenu `9 010/9 010` identique à EU EN) |
| `yw_lg_fr.fa` | `ALZF` (EU) | `190 350 504` | `4 829` / `9 011` | `191B6500...2C7ECF48` | `98/98` ✅ |
| `yw_lg_de.fa` | `ALZD` (EU) | `190 621 784` | `4 830` / `9 012` | `CECBBBB4...1DE5D515` | `98/98` ✅ |
| `yw_lg_it.fa` | `ALZI` (EU) | `189 711 620` | `4 830` / `9 011` | `84C1CE9E...752D3C1E` | `98/98` ✅ |
| `yw_lg_es.fa` | `ALZS` (EU) | `189 859 220` | `4 830` / `9 012` | `1DF4DD95...143824762` | `98/98` ✅ |

- **Focus EU `yw_lg_en.fa` vs USA `yw_lg_en.fa`** : exactement comme `yw_a.fa`, les **`9 010` fichiers internes sont 100 % bit-à-bit identiques** ; seuls les `16` octets d'en-tête **`ARC0+0x28..0x37`** diffèrent (`SHA-256` : `0DB6A1A4...85A94` EU vs `7555FFA5...2DCC1` US).
- **Écarts d'inventaire FR/DE/IT/ES vs EN (après normalisation `/<lang>/` et `_<lang>.`)** :
  - Les 4 langues partagent `+9` entrées (`8` fichiers de cartes `t402*`/`t403*`/`t411b01` `.xc` + `data/menu/quest_img/<lang>/qsa0085.xi`) et `-9` entrées (`t104i39`, `t104i61`, `t200g00`, `t401i21`, `t401i51`, `t402i09`, `t402i15`, `t411b01`, `t581d09`).
  - Suppléments spécifiques : `ev_pic0250.xa` (`FR`, `ES`), `ev063000007000.xc` (`DE`, `IT`, `ES`), `item_icon.xi` (`DE`).

### Audio et cinématiques (`.bcsar`, `.bcstm`, `.moflex`)

- **Flux audio `.bcstm`** : `5 308/5 308` fichiers communs entre EU EN (`ALZP`) et USA (`ALZE`) sont **bit-à-bit identiques** (`0` divergence).
- **Banques sonores `.bcsar`** : `yw_sound_en.bcsar` (`43 574 752` o, `7D81A1AF...B377A59A`) est **identique** sur EU EN et USA ; FR (`44 800 912` o), DE (`43 922 792` o), IT (`44 839 224` o) et ES (`45 759 920` o) ont chacune leur banque dédiée.
- **Cinématiques `.moflex`** :
  - `yw3_evop_0103_<lang>.moflex` : identique EU EN / USA (`26 501 120` o) ; spécifique pour FR (`26 486 784` o), DE (`26 492 928` o), IT (`26 431 488` o), ES (`26 494 976` o).
  - `yw3_evop_0003_{eu,us}.moflex` : **bit-à-bit identiques** malgré le suffixe `_eu`/`_us` (`19 720 192` o, `4509C244...B3460EB`).
  - **`yw3_eved_0003_{eu,us}.moflex`** : **seule vidéo distincte** entre EU et USA (`47 798 272` o `E45FCF6F...51FD7` EU vs `47 716 352` o `5E917366...22E65` US, delta `-81 920` o).

## 6. Commandes reproductibles

```powershell
# Comparer les 6 ROMs .3ds déchiffrées contre CTR-P-ALZP (avec caviardage automatique des chaînes SKU 16 o)
python tools/rom_diff.py compare ALZP.3ds ALZF.3ds ALZD.3ds ALZI.3ds ALZS.3ds ALZE.3ds `
  --addresses data/addresses.yml --json-out C:\chemin\hors\depot\diff_report.json

# Valider strictement les 98 tables pour n'importe quelle langue européenne
python tools/validate.py --dir C:\chemin\vers\extracted --lang de --strict
python tools/validate.py --dir C:\chemin\vers\extracted --lang es --strict
python tools/validate.py --dir C:\chemin\vers\extracted --lang it --strict
```

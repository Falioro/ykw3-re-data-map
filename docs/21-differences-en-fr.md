# 21 — Différences mesurées : `CTR-P-ALZP` (EN) vs `CTR-P-ALZF` (FR)

Comparaison octet par octet entre les deux dumps européens déchiffrés (voir [22-comparaison-roms-multi-regions.md](22-comparaison-roms-multi-regions.md) pour la matrice complète des **6 SKUs** : EU EN/FR/DE/IT/ES + USA `CTR-P-ALZE`) :
- **EN** : `Yo-Kai Watch 3 (Europe) (En,Fr,De,Es,It).3ds` (`4 294 967 296` o)
- **FR** : `Yo-Kai Watch 3 (France).3ds` (`4 294 967 296` o)

*(Aucune clé, chaîne secrète ni binaire n'est reproduit ici — cf. [LEGAL.md](../LEGAL.md).)*

## 1. En-têtes NCSD / NCCH / ExHeader

| Champ | EN (`CTR-P-ALZP`) | FR (`CTR-P-ALZF`) |
|---|---|---|
| Product Code (`0x4150`) | `CTR-P-ALZP` | `CTR-P-ALZF` |
| Title ID / Program ID (`0x4108` / `0x4118`) | `00040000001D6800` | `00040000001D6900` (`+0x100`) |
| Flags chiffrement (`0x418F`) | `0x04` (déchiffrée) | `0x04` (déchiffrée) |
| Fin média utilisé | `0xD6B64000` | `0xD6D7C000` (`+0x218000`) |
| `.text` / `.ro` / `.data` / `.bss` | `0x792730` / `0x6AC60` / `0x29250` / `0x5200C` | **Identiques** |
| `.code` compressé (`ExeFS`) | `4 912 340` o | `4 912 364` o (`+24` o) |
| `.code` décompressé | `8 552 448` o (`0x828000`) | `8 552 448` o (`0x828000`) |
| SHA-256 `.code` décompressé | `DA2C294E...83D8B0` | `F24024A7...CE946` |
| SMDH `region_lockout @0x2018` | `0x0000000C` (EU+AU) | `0x0000000C` (EU+AU) |

## 2. Diff `.code` décompressé : seulement `93` octets sur `8 552 448`

| Plage virtuelle | Octets | Différence EN → FR |
|---|---|---|
| `0x001050EC`, `0x0038CD9C`, `0x00527534`, `0x005427AC`, `0x00542FAC`, `0x005435C8`, `0x0059A380`, `0x0059A7D0`, `0x0074B0E0`, `0x0074B550`, `0x00762A58` | `11 × 1` o | Octet bas du Title ID (`'h'` = `0x68` → `'i'` = `0x69`) |
| `0x00105519..0x0010551A` | `2` o | `yw_sound_en.bcsar` → `yw_sound_fr.bcsar` |
| `0x00105536..0x00105537` | `2` o | `yw_lg_en` → `yw_lg_fr` |
| `0x0010C5F8`, `0x00125C60` | `2 × 1` o | Enum de langue `1` → `3` |
| `0x00527420..0x00527443` | `36` o | Ajustement d'appel lié à l'identifiant SKU |
| `0x00527528`, `0x005276BC` | `10` o × 2 | Identifiant numérique SKU (`2671814724` → `1442189065`) |
| `0x008A7B76..0x008A7B85`, `0x008A7BBE..0x008A7BCD` | `16` o × 2 | Chaîne de `16` octets propre au SKU (non reproduite, cf. [LEGAL.md](../LEGAL.md)) |

**Conséquence directe** : toutes les adresses `.code` / `.ro` / `.data` / `.bss` de [`data/addresses.yml`](../data/addresses.yml) sont **100 % identiques** entre `CTR-P-ALZP` (EN) et `CTR-P-ALZF` (FR).

## 3. Différences RomFS (`5 319` fichiers chacun)

- **Fichiers communs** : **`2 287`** dont **`/yw_a.fa` (`1 808 973 332` o @ `0x0057FB10`)**, **bit-à-bit identique** entre EN et FR :
  - SHA-256 : `24CF242ED62FBE8AF3D072FA4D872004BC231E6A455E9080A6A19F3C492333FC`.
  - Les **98 tables** de [`data/tables.json`](../data/tables.json) (hors textes localisés `yw_lg_*.fa`) s'appliquent donc à l'identique aux deux versions.
- **Fichiers localisés (`3 032` EN-only ↔ `3 032` FR-only)** :

| Ressource | EN (`CTR-P-ALZP`) | FR (`CTR-P-ALZF`) | Delta |
|---|---|---|---|
| Archive textes/UI | `yw_lg_en.fa` (`189 018 504` o) | `yw_lg_fr.fa` (`190 350 504` o) | `+1 332 000` o |
| Banque sonore | `yw_sound_en.bcsar` (`43 574 752` o) | `yw_sound_fr.bcsar` (`44 800 912` o) | `+1 226 160` o |
| Cinématique d'intro | `yw3_evop_0103_en.moflex` (`26 501 120` o) | `yw3_evop_0103_fr.moflex` (`26 486 784` o) | `-14 336` o |
| Flux audio `.bcstm` | `3 029` `*_en.dspadpcm.bcstm` | `3 029` `*_fr.dspadpcm.bcstm` | 1:1 |

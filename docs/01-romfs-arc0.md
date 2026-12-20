# 01 — RomFS (IVFC Level 3) & archives `ARC0` / `L5CC`

Outils : [`tools/romfs_extract.py`](../tools/romfs_extract.py), [`tools/l5cc.py`](../tools/l5cc.py), [`tools/arc0_extract.py`](../tools/arc0_extract.py).

## 1. RomFS (`0x00505000`)

| Structure | Offset rel. | Offset abs. `.3ds` | Valeur / Taille |
|---|---|---|---|
| En-tête IVFC | `RomFS+0x0` | `0x00505000` | Magic `IVFC`, v`0x10000`, `block_size=0x1000` |
| Level 3 Header | `RomFS+0x1000` | `0x00506000` | `0x28` o |
| DirEntryTable | `L3+0x3C` | `0x0050603C` | `0xA4` (`164` o) |
| FileEntryTable | `L3+0x540C` | `0x0050B40C` | `0x74700` (`476 928` o) |
| Data Base | `L3+0x79B10` | `0x0057FB10` | `5 319` fichiers au total |

Contenu racine notable :
- **`/yw_a.fa`** (`1 808 973 332` o @ `0x0057FB10`) — archive principale (note : **pas** `yw3_a.fa`, cf. [99-impasses.md](99-impasses.md)).
- **`/yw_lg_en.fa`** (`189 018 504` o @ `0x6C2AB930`) — archive de localisation EN.
- `/mov/*.moflex` (`8` vidéos) + `/snd/product/yw_sound_en.bcsar` (`43 574 752` o) + `5 308` flux `.bcstm`.

## 2. Structure `ARC0` / `L5CC`

### `yw_a.fa` (`1 808 973 332` o, `data_off = 0x107994`)

| Table | Plage | Méthode L5CC | Compressé | Décompressé | Invariant `nombre × pas` |
|---|---|---|---|---|---|
| `dirs` | `0x48..0x1F328` | 3 (Huffman 8-bit) | `127 712` | `160 660` | `8 033 × 20 = 160 660` (exact) |
| `dir_hashes` | `0x1F328..0x270AC` | 0 (Brut) | `32 132` | `32 128` | `8 032 × 4 = 32 128` |
| `entries` | `0x270AC..0xCD8A4` | 3 (Huffman 8-bit) | `681 976` | `850 048` | `53 128 × 16 = 850 048` (exact) |
| `names` | `0xCD8A4..0x107994` | 1 (LZ10) | `237 808` | `1 147 976` | Chaînes CP932 NUL-terminées |

Intégrité : `1` dossier sentinelle (`0xFFFFFFFF`), `8 032` dossiers + `53 128` fichiers vérifiés à **100 % CRC-32 IEEE**, `0` doublon.

### `yw_lg_en.fa` (`189 018 504` o, `data_off = 0x40450`)

| Table | Plage | Méthode L5CC | Compressé | Décompressé | Invariant `nombre × pas` |
|---|---|---|---|---|---|
| `dirs` | `0x48..0x10A4C` | 3 (Huffman 8-bit) | `68 100` | `96 580` | `4 829 × 20 = 96 580` (exact) |
| `dir_hashes` | `0x10A4C..0x155C0` | 0 (Brut) | `19 316` | `19 312` | `4 828 × 4 = 19 312` |
| `entries` | `0x155C0..0x31B88` | 3 (Huffman 8-bit) | `116 168` | `144 160` | `9 010 × 16 = 144 160` (exact) |
| `names` | `0x31B88..0x40450` | 1 (LZ10) | `59 592` | `328 667` | Chaînes CP932 NUL-terminées |

Intégrité : `1` dossier sentinelle, `4 828` dossiers + `9 010` fichiers vérifiés à **100 % CRC-32 IEEE**, `0` doublon.

## 3. Chargeur `.code` & recherche de dossiers

- Chargeur `ARC0` localisé à **`0x00125D3C..0x001260BC`** (lit l'en-tête de `0x48` o, vérifie le magic `ARC0` via `0x00905F3C → 0x00814990`, et initialise deux champs `uint16` consécutifs à `+0x18` / `+0x1A` par `strh` à `0x00125EE8..0x00125EEC` avant recopie de l'en-tête).
- **Preuve complète de `ARC0+0x18` (`uint16 dir_count`) et `ARC0+0x1A` (`uint16 dir_hash_count`)** :
  - Dans la recherche binaire `ARC0::FindFile` (**`0x001F4880..0x001F4A40`**, comparateur `@0x0083C0B8`), le jeu charge exclusivement les 16 bits bas `ldrh r4, [r0, #0x18]` (`0x001F48A0` et `0x001F49C4`) comme nombre d'entrées de `dirs` (`20` o par entrée, incluant la sentinelle `0xFFFFFFFF` testée à `0x001F49BC : mvn r1, #0`).
  - Les 16 bits hauts (`ARC0+0x1A`) encodent `dir_hash_count = len(dir_hashes) // 4 = dir_count - 1` (excluant la sentinelle) : vérifié sur `yw_a.fa` (`0x1F60 = 8 032` vs `0x1F61 = 8 033`) et `yw_lg_en.fa` (`0x12DC = 4 828` vs `0x12DD = 4 829`).

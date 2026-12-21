# 04 — RAM, sauvegarde (`head.yw`, `game%d.yw`) & AES-128

Outil : [`tools/yw_save.py`](../tools/yw_save.py).  
Adresses enregistrées dans [`data/addresses.yml`](../data/addresses.yml) (section `save_and_crypto`).

## 1. Preuves statiques dans `work/code.bin` (`CTR-P-ALZP`)

| Élément | Adresse `.code` / `.ro` / `.data` | Preuve |
|---|---|---|
| `Save Data Size` | ExHeader `0x43C0` | `0x80000` (`524 288` o / 512 KiB) |
| Chaîne `head.yw` | `0x0052166C` (et `0x0059A078`) | Référencée à `0x00521548` |
| Chaîne `sdmyw3:/yw_conv` | `0x0059A064` | Voisine de `head.yw` |
| Format `%s_game%d.yw` | `0x0059A978` | Référencée à `0x0059A05C`, `0x0074B100` |
| Gestionnaire `game%d.yw` | `0x0059A088` | Charge le singleton via `0x009061C4` (`.data`) |
| S-box AES-128 | `0x008AD530` (alt `0x008B4048`) | Référencée à `0x0084E8F8`, `0x0084EF04` |
| Vtable AES-128 | `0x008D723C` | `reset=0x00888388`, `init=0x0084E834`, `encrypt=0x0084E8FC`, `decrypt=0x0084EBD4` |
| Expansion de clé AES-128 | `0x0084E888..0x0084E8F4` | Boucle `44` mots (`cmp r4, #0x2C`) utilisant la S-box `0x008AD530` |
| Chiffrement bloc AES-128 | `0x0084E8FC` | `10` rondes (`mov r3, #0xA ; add sl, r0, #0xA0`), appelé par `0x0031DD78` |
| Wrappers AES-128 | `0x0031DCAC` / `0x0031DDA4` | Boucle blocs de `16` o (`0x10`), code d'erreur `0xE0E14826` |
| **`YWCipher` `ODD_PRIMES[256]`** | **`0x008A752E`** | **256 nombres premiers impairs `u16` (`3, 5, 7, ..., 1621`, suivis de `0xFFFF`)** |
| **`YWCipher` init** | **`0x00777234`** | Si `seed == 0`, tire via Xorshift128 (`0x00123240`), initialise S-box `0..255` + `0x10000` swaps |
| **`YWCipher` decrypt / encrypt** | **`0x00213E64` / `0x00213F00`** | Flux XOR indexé par `ODD_PRIMES` ; callers `0x00386068`, `0x003B4488`, `0x004B84A0` (pied `(crc32, seed)` via `0x001FE988`) |
| Polynôme CRC-32 IEEE | `0x0075A7FC` | `0xEDB88320` (aussi `0x008A5DA0`, `0x008C742C`, `0x008CA904`) |

## 2. Mesures vérifiées sur une vraie sauvegarde Azahar (`CTR-P-ALZP`)

| Fichier | Taille | Chiffrement | Structure vérifiée |
|---|---|---|---|
| **`head.yw`** | `420` o (`0x1A4`) | **`YWCipher`** (`ODD_PRIMES[256]` @ `0x008A752E`, `range(3)`, `0x1000` swaps) | Corps `412` o + pied `(crc32_enc, seed)` `8` o. Déchiffré **bit-à-bit** (`crc32_enc` valide, `330/412 = 80,1 %` de zéros) : en-tête `0xFFFE` (`0x00`), noms UTF-8 des 2 protagonistes à `0x20` et `0x38`, pied `0xFFFE` (`-0x04`). |
| **`sys1.yw`** | `188` o (`0xBC`) | Non chiffré | En-tête `0xFFFE` (`0x00`), pied `0xFFFE` (`0xB0`) + CRC-32 `sys1[:-8]` (`0xB4`). |
| **`game1.yw`** | `113 856` o (`0x1BCC0`) | **AES-128-CCM** (`0x00352FE8`) + **`YWCipher`** (`0x00213E64`) | Nonce `12` o (`0x00..0x0C`) + `4` o nuls (`0x0C..0x10`) + MAC `16` o (`0x10..0x20`) + flux chiffré (`0x20..`). Déchiffré **bit-à-bit** (`MAC_OK=True`, `CRC-32` interne valide, `98,3 %` de zéros) : **`46` sections `0xFFFE`** couvrant `0x00000..0x1BC98` (`113 816` o exacts). |

## 3. Dérivation AES-128-CCM & arbre des sections `game1.yw` (`0x007615E0..0x007616D4`)

- **Dérivation de la clé AES-128 (`16` o) à partir de `head.yw` déchiffré** (`0x007615E4..0x00761660`) :
  1. `w0 = u32(head_dec[0x0C])` (`0x003B3A94(head, 0)`).
  2. `slot_idx = u32(head_dec[0x10])` (`s = slot_idx - 1` si `!= 0` sinon `0`, pas `0xA8` à partir de `0x20`).
  3. `w2 = u32(head_dec[0x20 + s * 0xA8 + 0x38])` (`0x003B39CC(head, 2, 0)`).
  4. `warmup = sum(u32[6] @ head_dec[0x20 + s * 0xA8 + 0x40]) & 0xFF` (`0x003B3B60(head, 0)`).
  5. Initialisation `Xorshift128` (`0x00779D48`) avec `seed = w0 ^ w2`, `warmup` pas (`0x00779E4C`), puis `key[i] = next_u32() % 256` (`0x00779E00`, `i = 0..15`).
- **Déchiffrement en 2 couches** (`0x00761664..0x007616CC`) :
  1. **AES-128-CCM** (`0x00352FE8`, symétrique chiffrement `0x00353098`) : `L = 3`, `M = 16`, `AAD = ∅`, produit `N - 0x20` octets.
  2. **CRC-32 IEEE** (`0x002142B8`) sur `pt[:-8]` comparé à `u32(pt[-8:-4])`, puis **`YWCipher`** (`0x00213E5C`) avec graine `u32(pt[-4:])`.
- **Arbre des `46` sections `0xFFFE`** vérifié sur `game1.yw` réel (`en-tête 8 o : 0xFFFE, tag u16, (size<<8)|id u32`, `pied 4 o : 0xFFFE 0xFFFF`, total exact `0x1BC98 = 113 816` o) :
  - `0xF1` (racine, `113 804` o) → `0xF2` (en-tête `672` o) + `0xF3` (corps `113 108` o) :
    - `0x01` (`3 284` o : état monde / horloge / carte), `0x02` (`20` o : compteurs quotidiens / PRNG).
    - **`0x03`** (`12 132` o : inventaire Nathan — `0x04` `7 440` o, `0x05` `1 320` o, `0x06` `1 920` o, `0x13` `1 200` o, `0x32` `192` o) et **`0x18`** (`11 928` o : inventaire Ariane — `0x19` `7 440` o, `0x1A` `1 320` o, `0x1B` `1 920` o, `0x1C` `1 200` o).
    - **`0x23`** (`1 784` o : Busters T — `0x24` `576`, `0x25` `108`, `0x26` `48`, `0x30` `48`, `0x27` `576`, `0x28` `108`, `0x31` `236`).
    - **`0x07`** (`55 104` o : Yo-kai / Médailles), `0x0B` (`5 224` o : Médallium), `0x0F` (`4 008` o : quêtes).
    - **`0x08`** (`2 916` o : `0x09` `268` + `0x0A` `2 624`) & **`0x1D`** (`2 916` o : `0x1E` `268` + `0x1F` `2 624`) : paires symétriques équipe 3×3 / état actif Nathan & Ariane.
    - `0x14` (`9 688` o : drapeaux / coffres), `0x2A` (`880` o : Build-a-Nyan / extras), et sections auxiliaires (`0x17`, `0x11`, `0x21`, `0x12`, `0x0E`, `0x0D`, `0x0C`, `0x22`, `0x29`, `0x15`, `0x20`).

## 4. Structures internes vérifiées & CLI (`tools/yw_save.py`)

- **En-tête `head.yw` déchiffré (`412` o)** : `0x00` magic `0xFFFE`, `0x0C` `header_seed_word` (`u32`), `0x10` `active_slot` (`u32`, `1..3`), `0x20 + (slot - 1) * 0xA8` : nom protagoniste 1 (UTF-8, `24` o), `+0x18` nom protagoniste 2 (UTF-8, `24` o), `+0x38` `slot_seed_word` (`u32`), `+0x40..+0x58` `6 × u32` (somme `& 0xFF` = nombre de pas de chauffe PRNG).
- **Sections d'inventaire (pas uniforme de `12` o : `u16 flags, u16 qty, u32 item_crc32, u32 extra`)** :
  - Nathan (`0x03`) : `0x04` (`620 × 12 = 7 440` o), `0x05` (`110 × 12 = 1 320` o), `0x06` (`160 × 12 = 1 920` o), `0x13` (`100 × 12 = 1 200` o), `0x32` (`16 × 12 = 192` o).
  - Ariane (`0x18`) : `0x19` (`620 × 12`), `0x1A` (`110 × 12`), `0x1B` (`160 × 12`), `0x1C` (`100 × 12`).
  - Busters T (`0x23`) : `0x24` (`48 × 12 = 576` o), `0x25` (`9 × 12 = 108` o), `0x26` (`4 × 12 = 48` o).
- **Section `0x09` (`268` o, état actif Nathan)** : `+0x00` argent (`u32`, ex. `300` au démarrage), slots d'équipe pas `0x1C` (sentinelle vide `FF FF FF 00`).
- **Utilisation CLI** :
  ```powershell
  python tools/yw_save.py inspect path/to/head.yw path/to/game1.yw --json
  python tools/crank_predict.py from-save --head path/to/head.yw --game path/to/game1.yw
  ```

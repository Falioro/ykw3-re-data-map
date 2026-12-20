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
| **`game1.yw`** | `113 856` o (`0x1BCC0`) | Couche externe AES-128-CCM | Nonce de `12` o à `0x00..0x0C` + `4` o nuls (`0x0C..0x10`) + flux chiffré. |

## 3. Points ouverts

- `[à confirmer]` Dérivation exacte de la clé/nonce complète AES-128-CCM et arbre des sections internes (équipe 3×3, inventaire, Busters T, horloge, PRNG) dans `game1.yw`.

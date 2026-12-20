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
| Expansion de clé AES-128 | `0x0084E888..0x0084E8F4` | Boucle `44` mots (`cmp r4, #0x2C`) utilisant la S-box `0x008AD530` |
| Chiffrement bloc AES-128 | `0x0084E8FC` | `10` rondes (`mov r3, #0xA ; add sl, r0, #0xA0`) |
| Polynôme CRC-32 IEEE | `0x0075A7FC` | `0xEDB88320` (aussi `0x008A5DA0`, `0x008C742C`, `0x008CA904`) |

## 2. Points ouverts (nécessitent une sauvegarde réelle)

- `[à confirmer]` Dérivation exacte de la clé/nonce AES-128-CCM pour `game1.yw` et présence éventuelle de `YWCipher` sur `head.yw`.
- `[à confirmer]` Arbre complet des sections internes et offsets de champs (équipe 3×3, inventaire, Busters T, horloge, PRNG) dans `game1.yw`.

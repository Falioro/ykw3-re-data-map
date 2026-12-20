# 99 — Journal des impasses & hypothèses réfutées

Toute piste testée et invalidée sur Yo-kai Watch 3 (`CTR-P-ALZP`) est consignée ici avec sa preuve.

1. **Extraction automatisée de Mt. Wildwood bloquée** : les requêtes HTTP (`urllib` / `curl.exe`) vers `https://mtwildwood.net/fr/yw3/` et `/mechanics` renvoient un défi Cloudflare HTTP `403` (`Cf-Mitigated: challenge`) et Wayback CDX renvoie HTTP `429`. Les détails communautaires non vérifiés directement dans YKW3 portent donc la balise `[à confirmer]`.
2. **Nom d'archive `yw3_a.fa` inexistant** : par analogie avec YKW1/YKW2 (`yw1_a.fa`, `yw2_a.fa`), on attendait `yw3_a.fa`. L'inspection IVFC RomFS de `CTR-P-ALZP` prouve que les archives racine sont **`yw_a.fa`** (`1 808 973 332` o @ `0x0057FB10`) et **`yw_lg_en.fa`** (`189 018 504` o @ `0x6C2AB930`).
3. **Extraction unitaire RomFS dans `ctrtool` v1.3.0** : `ctrtool` propose `--listromfs` et `--romfsdir` complet sans filtre de fichier unique. Contourné proprement par [`tools/romfs_extract.py`](../tools/romfs_extract.py).
4. **Décalage de l'octet d'encodage T2b (`-0x0B` → `-0x0A`)** : le pied T2b de YKW3 porte `0x01` à `buf[-0x0B]` aussi bien pour CP932 que pour UTF-8. La distinction réelle se trouve à **`buf[-0x0A]`** (`0x00` = CP932, `0x01` = UTF-8), vérifié sur les `14 827` `.cfg.bin` de `yw_a.fa` et `yw_lg_en.fa`.
5. **Pas des sections `jump` et `instr` dans `XQ32`** : tester `jump_count * 8` et `instr_count * 4` échoue systématiquement sur `BattleMenu_001.xq`, `BattleMenu_Ex_Blaster.xq` et `cmn_yokaispot_event.xq`. Les tailles décompressées exactes sont **`jump_count * 12`** et **`instr_count * 12`** (alors que `func` = `24` o et `arg` = `8` o).

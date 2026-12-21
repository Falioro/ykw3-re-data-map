# 19 — Catalogue vérifié : Objets, Équipements, Âmes & Armes/Boucliers Busters T

Source unique : `data/res/item/item_config_0.03.46.cfg.bin` (`208 048` o, `5 031` nœuds) jointe à `data/res/text/item_text_en.cfg.bin` (`1 872` entrées `NOUN_INFO`).

| Catégorie | Tag | Effectif exact | Pas (o) | Section (o) |
|---|---|---|---|---|
| Gemmes d'Âme | `ITEM_SOUL` | `707` | `80` | `56 560` |
| Consommables (nourriture, parfums, soin) | `ITEM_CONSUME` | `365` | `100` | `36 500` |
| Insectes & poissons (normal + rare) | `ITEM_CREATURE` | `242` | `84` | `20 328` |
| Objets clés | `ITEM_IMPORTANT` | `193` | `80` | `15 440` |
| Objets de drapeaux/événements | `ITEM_FLAG_MANAGE` | `174` | `80` | `13 920` |
| Équipements standards | `ITEM_EQUIPMENT` | `83` | `100` | `8 300` |
| Objets de combat Busters T | `ITEM_HACKSLASH_BATTLE` | `59` | `104` | `6 136` |
| Armes & boucliers Busters T | `ITEM_HACKSLASH_EQUIPMENT` | `45` | `100` | `4 500` |
| Trésors cachés | `ITEM_HIDDEN_TREASURE` | `4` | `80` | `320` |
| **Total exact** | — | **`1 872`** | — | **`== item_text_en NOUN_INFO`** |

## Génération locale

```powershell
python tools/items_shops.py summary --dir C:\chemin\vers\extracted
python tools/validate.py --dir C:\chemin\vers\extracted --lang fr --strict
```

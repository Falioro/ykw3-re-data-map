# 20 — Catalogue vérifié : Boutiques, Fusions, Récompenses & Friendbook

Outil : [`tools/items_shops.py`](../tools/items_shops.py).

| Système | Fichier | Tag | Effectif exact | Pas (o) | Section (o) |
|---|---|---|---|---|---|
| Liste globale des boutiques | `def_shoplist.cfg.bin` | `SHOP_LIST_INFO` | **`84`** | `16` | `1 344` |
| Fichiers boutiques individuels | `data/res/shop/shop_shp*.cfg.bin` | — | **`84` fichiers** | — | Correspondance 1:1 |
| Boutique alternative | `another_shop.cfg.bin` | `SHOP_ITEM` | `155` | `32` | `4 960` |
| Campagnes d'achat | `purchase_campaign.cfg.bin` | `CAMPAIGN_ITEM` | `208` | `20` | `4 160` |
| Fusions (objets & Yo-kai) | `combine_config_0.03.43.cfg.bin` | `COMBINE_INFO` | `111` | `40` | `4 440` |
| Récompenses système | `reward_config_0.01r.cfg.bin` | `REWARD_INFO_DATA` | `463` | `32` | `14 816` |
| Friendbook (profils) | `friendbook_config_0.03.30.cfg.bin` | `FRIENDBOOK_ADDRESS_INFO` | `75` | `12` | `900` |
| Différences régionales | [21-differences-en-fr.md](21-differences-en-fr.md) | `yw_a.fa` SHA-256 | Identique | — | EN `CTR-P-ALZP` vs FR `CTR-P-ALZF` (`93` o `.code` diff) |

## Commandes CLI

```powershell
python tools/items_shops.py summary --dir C:\chemin\vers\extracted
python tools/world_events.py summary --dir C:\chemin\vers\extracted
python tools/minigames.py summary --dir C:\chemin\vers\extracted
python tools/busters_t.py summary --dir C:\chemin\vers\extracted
```

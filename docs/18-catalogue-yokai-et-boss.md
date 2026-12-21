# 18 — Catalogue vérifié : Yo-kai, Boss, Médaillier & Talents

Conformément à [LEGAL.md](../LEGAL.md), ce dépôt ne redistribue aucune table extraite complète ; ce document fixe les **effectifs et schémas exacts** vérifiés sur `CTR-P-ALZP` (reproductibles via [`tools/yokai.py`](../tools/yokai.py) et [`tools/items_shops.py`](../tools/items_shops.py)).

| Jeu de données | Fichier | Tag | Effectif exact | Pas | Section (o) |
|---|---|---|---|---|---|
| Fiches de base Yo-kai | `chara_base_0.03.25.cfg.bin` | `CHARA_BASE_YOKAI_INFO` | `951` | `140` | `133 140` |
| Paramètres complets (Yo-kai + Boss) | `chara_param_0.03.25.cfg.bin` | `CHARA_PARAM_INFO` | `1 156` | `180` | `208 080` |
| Paramètres de combat | `battle_chara_param_0.03.25.cfg.bin` | `BATTLE_CHARA_PARAM_INFO` | `1 156` | `48` | `55 488` |
| Parties de boss | `battle_chara_param_0.03.25.cfg.bin` | `BOSS_PARTS_INFO` | `311` | `108` | `33 588` |
| Médaillier | `dictionary_config_0.03.23.cfg.bin` | `DICTIONARY_PARAM` | `698` | `28` | `19 544` |
| Légendaires (dictionnaire) | `dictionary_config_0.03.23.cfg.bin` | `LEGEND_DATA_CONFIG` | `12` | `100` | `1 200` |
| Légendaires (config sceaux) | `legend_config_0.01.cfg.bin` | `LEGEND_DATA_CONFIG` | `8` | `92` | `736` |
| Textes noms EN | `chara_text_en.cfg.bin` | `NOUN_INFO` | `1 159` | `68` | `78 812` |
| Descriptions EN | `chara_desc_text_en.cfg.bin` | `TEXT_INFO` | `753` | `20` | `15 060` |
| Techniques (combat) | `skill_config_0.03.34.cfg.bin` | `SKILL_CONFIG_INFO` | `2 497` | `64` | `159 808` |
| Noms techniques EN | `skill_text_en.cfg.bin` | `NOUN_INFO` | `1 844` | `68` | `125 392` |
| Talents (normaux) | `chara_ability_5.00.40.cfg.bin` | `CHARA_ABILITY_CONFIG_INFO` | `519` | `24` | `12 456` |
| Talents (Busters T) | `hackslash_chara_ability_0.01t.cfg.bin` | `CHARA_ABILITY_CONFIG_INFO` | `348` | `100` | `34 800` |

## Génération locale (EN / FR)

```powershell
# Résumé JSON des effectifs
python tools/yokai.py summary --dir C:\chemin\vers\extracted

# Export du catalogue complet (JSON ou Markdown, langue EN ou FR)
python tools/yokai.py catalog --dir C:\chemin\vers\extracted --lang fr --format md

# Calcul exact EXP (courbes 0..6, .ro 0x008A7868) et stats Lv.1..99 (0x003F08DC)
python tools/yokai.py exp --level 50 --curve 0
python tools/yokai.py stats --base1 30 --base99 280 --level 50 --iv1 8
```

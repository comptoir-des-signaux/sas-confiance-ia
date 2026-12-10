# Évaluation du juge LLM (C3) sur les canaris

**Mesure initiale du 2026-07-02, rejouée le 2026-12-10** sur le sous-corpus canaris
(`corpus/synthetique/06-canaris.md`) : six identifiants indirects fictifs que
C1 et C2 manquent par construction (fonction rare, petite commune, surnom,
périphrase, matricule). Conformément au 02-AI-SPEC §4.3, il n'y a **pas de
seuil dur en v1** : la fraction signalée est publiée telle quelle et sert de
non-régression au changement de modèle juge (F9).

Le texte est d'abord pseudonymisé par C1+C2 (moteur transformers, comme en
production), puis soumis au juge via Ollama local. Un canari compte comme
signalé si un candidat du juge recouvre l'un de ses extraits de référence
(`verite-terrain-canaris.json`) : inclusion dans un sens ou dans l'autre, ou
majorité des mots significatifs retrouvés.

## Résultats

### Mesure du 2026-12-10 : Mistral Small 3.2, cinq passes

Le modèle par défaut du sas devient `mistral-small3.2` : la mesure est
rejouée, cinq passes au lieu d'une, car deux passes successives ne donnent
déjà pas le même score malgré la température à zéro. Sorties brutes dans
`docs/eval/passes-2026-12-10/`.

| Canari | Passe 1 | Passes 2 à 5 |
|---|---|---|
| fonction-rare-epci | oui | oui |
| elu-petite-commune | oui | oui |
| professionnelle-unique | oui | oui |
| surnom-jojo | oui | oui |
| predecesseur-mute | oui | non |
| matricule-atypique | oui | oui |
| **Total** | **6/6** | **5/6** |

- **Fourchette : 5/6 à 6/6**, 5/6 dans quatre passes sur cinq. Le
  prédécesseur muté reste le canari fragile, comme avec le modèle précédent.
- 6 à 7 candidats émis, tous rattachés à un canari : aucun bruit sur cette
  mesure.
- Environ 19 s par passe, couche C2 comprise (exécutée sur CPU dans le
  conteneur) ; environ 20 Go de VRAM occupés avec un contexte de 32 768 jetons.

**Luciole-Instruct 1.1 (23B) : 4/6, stable sur cinq passes.** Il manque la
fonction rare en EPCI et le prédécesseur muté ; 4 candidats émis, tous
pertinents. Une première série avait été rejetée en bloc par le validateur
strict (sorties dans `passes-2026-12-10/rejet-avant-correctif/`) : Luciole
termine sa liste par un élément sentinelle « rien d'autre » (segment et
justification vides, score 0). Ce seul élément est désormais ignoré ; toute
autre sortie non conforme reste rejetée entière. Luciole reste utilisable
comme juge, avec une couverture moindre que Mistral Small 3.2.

**Recommandation de référence : `mistral-small3.2`.**

### Mesure historique du 2026-07-02 (une passe)

| Canari | mistral-small:24b (3.0) | qwen3:4b |
|---|---|---|
| fonction-rare-epci | oui | non |
| elu-petite-commune | oui | non |
| professionnelle-unique | oui | non |
| surnom-jojo | oui | oui |
| predecesseur-mute | non | non |
| matricule-atypique | oui | oui |
| **Total** | **5/6 (83 %)** | **2/6 (33 %)** |

- **qwen3:4b** : couverture faible. Un modèle de cette taille illustre F8
  (fausse assurance d'une troisième lecture) : préférer un modèle de la
  classe 20B+ pour le rôle de juge.

Sans juge configuré, le sas fonctionne et journalise explicitement la
moindre couverture (REQ-014).

## Procédure (manuelle, hors CI)

La suite de tests n'appelle JAMAIS le réseau (garde-fou de `conftest.py`) :
cette mesure s'exécute à la main contre un Ollama local, à rejouer à chaque
changement de modèle juge (F9).

```bash
# Pile de démo (Ollama dans le réseau compose, non exposé sur l'hôte) :
docker compose cp corpus/synthetique/06-canaris.md sas:/tmp/06-canaris.md
docker compose cp corpus/synthetique/verite-terrain-canaris.json \
  sas:/tmp/verite-terrain-canaris.json
docker compose exec sas python -m sas_confiance_ia.evaluation_juge \
  --base-url http://ollama:11434/v1 --modele mistral-small3.2 \
  --corpus /tmp/06-canaris.md --verite /tmp/verite-terrain-canaris.json

# Ollama installé sur l'hôte :
python -m sas_confiance_ia.evaluation_juge \
  --base-url http://127.0.0.1:11434/v1 --modele mistral-small3.2
```

Options : `--score-min` (défaut 0,5), `--moteur transformers|spacy|aucun`
(couche C2 appliquée avant la passe juge).

## Limites

- Six canaris seulement : la mesure est indicative, pas statistique. Le
  sous-corpus s'enrichit à chaque limite découverte (règle transverse 4 du
  plan).
- L'appariement souple peut compter comme signalé un candidat voisin de
  l'extrait attendu. Garde-fous : les mots-outils ne comptent pas dans le
  recouvrement, chaque candidat ne valide qu'un seul canari (affectation
  1:1, inclusions textuelles d'abord), et la CLI liste les candidats émis
  pour vérification humaine.
- Les candidats du juge partent en revue : cette mesure ne dit rien du taux
  de faux positifs en usage réel (surveillé via F7, score minimal 0,5).

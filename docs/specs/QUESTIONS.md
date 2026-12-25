# QUESTIONS : ambiguïtés de spec et arbitrages

Registre prévu par le 06-HANDOFF : toute ambiguïté rencontrée pendant
l'implémentation est consignée ici avec l'interprétation retenue (la plus
protectrice pour les données) et son statut d'arbitrage.

## Q1 : REQ-011 contre REQ-002 (coréférence contre aller-retour exact)

**Constat (2026-07-02, Lot 11).** REQ-011 exige que toutes les mentions d'une
même personne (« Jean Dupont », « M. Dupont ») reçoivent le même
`[PERSONNE_001]`. Un placeholder n'ayant qu'une seule valeur de restitution
dans le vault, la ré-identification restitue nécessairement une forme unique :
l'aller-retour exact au caractère près (REQ-002) ne peut pas tenir sur les
mentions fusionnées.

**Arbitrage (Pascal Chevallot, 2026-07-02) : canonique restaurée.**

- Tous les alias d'une personne partagent le même placeholder (REQ-011 tenu
  tel qu'écrit) ; le vault restitue la **forme canonique**, c'est-à-dire la
  forme la plus complète connue du dossier (« Jean Dupont », même là où la
  pièce disait « M. Dupont »).
- REQ-002 s'interprète désormais ainsi : aller-retour exact au caractère près
  pour toutes les entités, **à la forme canonique près pour les alias
  fusionnés par la coréférence**. Sans coréférence (option désactivée), le
  caractère près reste garanti partout.
- La fusion n'opère que sur des règles sûres ; toute ambiguïté (deux
  homonymes partiels possibles) crée un placeholder distinct et est signalée
  pour revue (F4 : jamais de fusion hasardeuse).

**Limite documentée.** Deux personnes distinctes partageant un nom de famille
ne sont jamais fusionnées sur le nom seul dès que l'ambiguïté existe ; en
contrepartie, une mention « M. Dupont » antérieure à toute mention complète
crée sa propre entité, rattachée ensuite si « Jean Dupont » apparaît et
qu'aucun autre Dupont n'est connu du dossier. Les civilités de genres
contradictoires (« M. Dupont » / « Mme Dupont ») ne fusionnent jamais ; en
revanche, sans base de prénoms genrés, « Mme Dupont » se rattache à un
« Jean Dupont » connu si aucune civilité masculine n'a été vue : risque
résiduel F4 assumé et documenté. Une liaison sur forme réduite reste stable
mais repasse en revue dès qu'un homonyme apparaît dans le dossier.

## Q2 : ré-identification sans authentification (périmètre v1)

**Constat (2026-07-02, Lot 12).** `/ui/reidentifier` (et le proxy avec
`X-Dossier-Id`) permettent à quiconque atteint le port du sas de faire
restituer les valeurs d'un dossier : les placeholders sont énumérables par
construction. Le HANDOFF exclut explicitement l'authentification des
Phases 0-1.

**Interprétation retenue (à arbitrer pour la Phase 2).** Le périmètre v1 est
la **zone de confiance mono-utilisateur** : écoute sur la boucle locale par
défaut, identifiant de dossier non devinable généré par l'UI, chaque
ré-identification UI journalisée (métadonnées seules). Toute exposition
au-delà de la boucle locale est un choix explicite de déploiement, documenté
comme hors périmètre v1. L'authentification (jeton par dossier ou frontal)
est un chantier de Phase 2 à arbitrer avec les topologies T2-T4.

## Q3 : afficher le texte d'origine en mode sérieux (côte à côte pédagogique)

**Constat (2026-07-02, préparation Phase 2).** L'interface de référence
(rbochet/amo-presidio) et le besoin pédagogique des ateliers appellent un
affichage côte à côte du texte d'origine et du texte pseudonymisé, avec
mise en évidence des entités détectées. Or la règle du mode sérieux (Lot 12)
était « types, positions, scores et comptes, jamais de valeur ».

**Arbitrage (Pascal Chevallot, 2026-07-02) : côte à côte dans les deux modes.**

- Le document affiché appartient à l'utilisateur et reste dans sa boucle
  locale : le montrer à côté du texte pseudonymisé, entités surlignées, ne
  révèle rien qu'il ne possède déjà. L'affichage est admis en mode sérieux
  comme en mode démo.
- La règle du mode sérieux se précise ainsi : la **réponse du serveur** ne
  contient jamais les valeurs détectées ni le vault ; le surlignage se
  calcule **côté client** à partir des positions (début/fin) déjà exposées,
  sur le texte que le navigateur détient. Le contrat d'API du mode sérieux
  est inchangé.
- Pour les fichiers (Lot 15), le texte extrait par le serveur revient au
  navigateur : c'est le document de l'utilisateur, pas une valeur du vault.
  Le journal reste en métadonnées seules (REQ-003).

**Application au juge C3 (2026-07-02, revue Lot 13).** Les candidats du juge
voyagent eux aussi en positions (début/fin dans un texte que le client
possède : le texte pseudonymisé pour l'UI, le message original pour le
proxy), jamais en extrait brut en mode sérieux. La justification (prose du
modèle, susceptible de citer des valeurs) n'est exposée qu'en mode
démonstration. Un candidat non localisable dans le texte (paraphrase,
hallucination F7) est écarté et compté, jamais transmis en clair.

## Q4 : identifiants structurés à clé invalide (fail-safe contextuel)

**Constat (2026-07-02, test réel sur PV fictif de conseil médical).** La
détection C1 héritait de la philosophie « clé validée ou rien » : excellente
précision, mais un document d'atelier aux clés fictives (12 NIR, 11 SIRET,
2 IBAN à clés invalides) traverse le sas EN CLAIR, et une faute de frappe
dans un NIR réel fuirait de même. Deux NIR à clé invalide passaient par
hasard le Luhn et partaient en [CARTE_xxx]. Aucun reconnaisseur RPPS,
matricule ni code postal.

**Arbitrage (Pascal Chevallot, 2026-07-02) : masquer en contexte.**

- Un motif structurel (NIR, SIRET, SIREN, IBAN) à clé INVALIDE est masqué
  dès qu'un mot de contexte explicite le précède (« NIR », « sécurité
  sociale », « SIRET », « IBAN »...), sous un type distinct `*_SUSPECT` à
  score moindre : le réviseur voit que la clé n'a pas validé (donnée fictive
  ou faute de frappe). La clé valide reste le cas sûr, prioritaire.
- Sans contexte, un motif à clé invalide reste ignoré (précision préservée,
  limite documentée) : le juge C3 reste la parade pour ces cas.
- Nouveaux types : RPPS (11 chiffres en contexte « RPPS », clé Luhn non
  exigée : la fuite prime), MATRICULE (contexte « matricule »), CODE_POSTAL
  (5 chiffres devant un mot capitalisé).
- Le PV fictif entre au corpus (`07-conseil-medical.md`) avec son oracle :
  la non-fuite REQ-001 le couvre désormais.

**Limites documentées.** Les numéros de rue restent en clair (« 27
[LIEU_006] ») ; « CONSEIL MÉDICAL » en majuscules échappe au NER ; les
pathologies restent en clair PAR CONCEPTION (utilité métier : politiques par
type au Lot 14, généralisation en Phase 3) ; la coréférence ne rattache que
les PERSONNE (une ORGANISATION peut recevoir deux placeholders selon la
forme de surface).

## Q5 : surrogates réalistes contre contrôle d'intégrité (REQ-012 contre F5)

**Constat (2026-07-02, Lot 14).** En mode surrogate, le placeholder devient
un nom factice (« Camille Roussel » pour `[PERSONNE_001]`). La lecture
tolérante de l'intégrité (F5 : crochets perdus, casse, faute sur le type)
n'a plus de motif structurel à raccrocher : si le LLM répond « Mme
Roussel », rien ne distingue un surrogate altéré d'un nom inventé par le
modèle, et la ré-identification de cette mention échoue sans blocage
possible. La consigne de préservation des jetons n'a pas non plus d'objet
sur un nom factice.

**Arbitrage (Pascal Chevallot, 2026-07-02) : assumer et documenter.**

- Le mode surrogate est un choix par dossier, jamais un défaut d'instance :
  le mode placeholder reste le défaut protecteur, à intégrité pleine.
- Architecture en couche de rendu : le vault et la coréférence raisonnent
  toujours en `[PERSONNE_NNN]` (compteurs, alias et forme canonique
  intacts) ; le surrogate est mémorisé dans le vault comme correspondance
  de rendu et reste stable sur tout le dossier, redémarrages compris.
- Contrôle d'intégrité : la réponse repasse d'abord par les placeholders
  (correspondance exacte, les surrogates les plus longs d'abord). Un
  surrogate omis est signalé « manquant » comme un placeholder omis ; un
  placeholder `[TYPE_NNN]` inconnu bloque toujours.
- La consigne de préservation des jetons n'est injectée que si le payload
  contient réellement des jetons.

**Limites documentées.** Un surrogate altéré par le LLM (civilité seule,
casse, faute) n'est ni restauré ni détecté : la mention reste factice dans
la réponse ré-identifiée. Le genre d'un surrogate est tiré des civilités
vues dans le dossier (« M. », « Mme ») ; sans civilité, tirage libre. Un
surrogate n'entre jamais en collision avec un nom déjà connu du dossier
(réel ou factice), mais une pièce ultérieure du dossier peut, en théorie,
contenir naturellement le nom tiré : risque résiduel assumé. Portée v1 :
PERSONNE uniquement, les autres types gardent leurs placeholders typés.

## Q6 : fichiers, PDF caviardé et métadonnées des exports (Lot 15)

**Constat (2026-07-03, Lot 15).** Deux points laissés ouverts par le plan :
l'export PDF caviardé (rectangles noirs façon amo-presidio) exige PyMuPDF,
licence AGPL, compatible EUPL-1.2 selon la matrice européenne mais
contaminante pour qui redéploie un sas modifié ; et l'export .docx
reconstruit doit porter des métadonnées propres, sans marqueur de
génération automatique (exigence REQ-015 sur les fichiers livrés).

**Arbitrage (Pascal Chevallot, 2026-07-03).**

- **PDF caviardé exclu de la v1** : le commun reste entièrement
  MIT/BSD/EUPL, sans clause contaminante à expliquer aux DSI. Le besoin est
  couvert par les exports .txt et .docx pseudonymisés ; le caviardage PDF
  est une piste (Phase 3 ou extra optionnel).
- **Métadonnées des exports .docx : recopiées du document source** (elles
  appartiennent à l'utilisateur), mais passées ELLES AUSSI à la détection :
  un nom ou un courriel en propriété (auteur, commentaires) ne fuit pas par
  la bande.

**Limites documentées.** Un paragraphe modifié perd sa mise en forme fine
(python-docx remplace ses runs) ; un paragraphe sans détection garde la
sienne. L'ordre paragraphes puis tableaux de l'extraction ne préserve pas
l'entrelacement d'origine (l'export .docx, lui, modifie en place). Les PDF
scannés sont refusés : pas d'OCR en v1. Le nom du fichier déposé revient au
navigateur mais n'entre jamais au journal (REQ-003).

## Q7 : « France » masquée comme un lieu (utilité contre protection)

**Constat (2026-12-25).** « Quelle est la capitale de la France ? » partait en
« Quelle est la [LIEU_001] ? » et le modèle ne pouvait pas répondre. Le NER
reconnaît tout toponyme, sans distinguer un pays d'une petite commune.

**Arbitrage (Pascal Chevallot, 2026-12-25) : « France » seule reste en clair.**

- Liste fermée à ce seul nom. Les autres pays restent masqués (« né au
  Sénégal » peut révéler une origine), comme les villes, régions et
  organismes (« Paris », « CNIL »).
- Reste masquée : « France » précédée d'une civilité, accolée à un nom
  propre (« France Dupuis », « DUPUIS France »), dans une voie (« rue de
  France ») ou un nom composé (« Île-de-France »).
- Reste masquée aussi dans une liste ou un tableau de noms (à côté d'une
  virgule, d'un point-virgule, d'une barre ou d'une tabulation), après un champ
  « Prénom » ou « Nom », et accolée à une personne ou un organisme détecté.
  « en France » et « la France » échappent aux règles de séparateur et de
  voisinage : ce ne sont pas des tournures de prénom. Conséquence assumée :
  « Lyon, France » est masquée en entier.
- L'entité conservée est toujours comptée au journal. Une politique LIEU
  « masquer » ou « revue » garde la main.

**Limites documentées.** « France » employée seule comme prénom, sans aucun de
ces indices (« France a appelé ce matin »), et prise par le NER pour un lieu,
reste en clair. Une question sur une
ville ou un organisme reste mal servie par le sas.

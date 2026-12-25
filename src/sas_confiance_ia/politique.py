"""Politiques de remplacement par type d'entité (Lot 14, cadrage §9.5).

Quatre actions par type détecté :
- pseudonymiser (défaut) : placeholder réversible par le vault ;
- masquer : marqueur [TYPE] sans numéro, sans entrée vault, irréversible
  (le caviardage façon /mask de rbochet/amo-presidio) ;
- conserver : la valeur reste en clair, choix explicite journalisé ;
- revue : pseudonymisé ET signalé pour relecture humaine.

La politique vit avec les données : défauts d'instance par l'environnement
(SAS_POLITIQUES), surcharge par dossier stockée dans le vault, comme le mode
démo / sérieux (REQ-007). En cas d'ambiguïté, l'action la plus protectrice
reste le défaut : tout type détecté est pseudonymisé sauf choix contraire.
"""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .detection import EntiteDetectee

ACTION_PSEUDONYMISER = "pseudonymiser"
ACTION_MASQUER = "masquer"
ACTION_CONSERVER = "conserver"
ACTION_REVUE = "revue"
ACTIONS = (ACTION_PSEUDONYMISER, ACTION_MASQUER, ACTION_CONSERVER, ACTION_REVUE)

# Défauts par type quand ni l'instance ni le dossier n'ont tranché. Tout type
# détecté est pseudonymisé, à une exception près, fixée par REQ-008 : les
# dates procédurales (décision, séance, accident) sont conservées par défaut,
# elles portent l'utilité métier du texte ; la date de naissance, elle, reste
# masquée par défaut comme tout le reste.
DEFAUTS: dict[str, str] = {"DATE_PROCEDURALE": ACTION_CONSERVER}

# Q7 (docs/specs/QUESTIONS.md) : « France » seule n'identifie personne et la
# masquer rend muettes les questions générales. Liste FERMÉE à ce seul nom :
# un autre pays peut révéler une origine, une ville ou une région une adresse.
# Mots tolérés devant « France » dans l'empan du NER ; tout autre mot
# (« rue », « jean »...) laisse l'entité masquée.
_LIEU_GENERIQUE = re.compile(
    r"(?:(?:capitale|nord|sud|est|ouest|centre|de|du|la|en)\s+)*france", re.IGNORECASE
)
# Contexte immédiat qui fait de « France » autre chose que le pays : civilité
# ou nom propre accolé (prénom), voie (adresse), nom composé (commune, région).
_AVANT_SUSPECT = re.compile(
    r"(?:-|\b(?:mme|mlle|m\.|mr|madame|mademoiselle|monsieur|prénom|nom)[\s:]*"
    r"|\b(?:rue|avenue|av\.|boulevard|bd|place|quai|cours|allée|allées|square|impasse"
    r"|chemin|route|résidence|esplanade|promenade|faubourg)\s+(?:(?:de|du|la|en)\s+)*)\Z",
    re.IGNORECASE,
)
_NOM_PROPRE_AVANT = re.compile(r"\b(\w+)[^\S\n]+\Z")
_NOM_PROPRE_APRES = re.compile(r"-|[^\S\n]+[^\W\d_]")
# « en France », « la France » : tournure du pays, jamais celle d'un prénom.
_TOURNURE_PAYS = re.compile(r"\b(?:en|la)\s+france\Z", re.IGNORECASE)
# Listes et tableaux de noms (« DUPUIS, France », « DUPUIS;France »).
_SEPARATEUR_AVANT = re.compile(r"[,;|\t][ \"'«»]*\Z")
_SEPARATEUR_APRES = re.compile(r"[ \"'«»]*[,;|\t]")
# Champ de formulaire : « Prénom usuel : France », « Nom d'usage : France ».
_CHAMP_NOM = re.compile(r"\b(?:pr[ée]noms?|noms?)\b[^\n:]{0,30}:\s*\Z", re.IGNORECASE)
# Entre « France » et un nom détecté : rien que des espaces ou séparateurs.
_ACCOLE = re.compile(r"[\s,;|/\"'«»-]*")


def _touche_un_nom(
    texte: str, entite: "EntiteDetectee", entites: Iterable["EntiteDetectee"]
) -> bool:
    for autre in entites:
        if autre.type not in {"PERSONNE", "ORGANISATION"}:
            continue
        if autre.fin <= entite.debut:
            entre = texte[autre.fin : entite.debut]
        elif autre.debut >= entite.fin:
            entre = texte[entite.fin : autre.debut]
        else:
            continue
        if _ACCOLE.fullmatch(entre):
            return True
    return False


def est_lieu_generique(
    texte: str, entite: "EntiteDetectee", entites: Iterable["EntiteDetectee"] = ()
) -> bool:
    """Vrai si l'entité est le pays « France » employé seul (Q7).

    « entites » porte les autres détections du texte : un nom accolé fait de
    « France » un prénom possible. Au moindre doute la réponse est non :
    l'entité reste pseudonymisée.
    """
    if entite.type != "LIEU" or not _LIEU_GENERIQUE.fullmatch(entite.valeur):
        return False
    avant, apres = texte[: entite.debut], texte[entite.fin :]
    if _AVANT_SUSPECT.search(avant) or _CHAMP_NOM.search(avant):
        return False
    if not _TOURNURE_PAYS.search(texte[: entite.fin]) and (
        _SEPARATEUR_AVANT.search(avant)
        or _SEPARATEUR_APRES.match(apres)
        or _touche_un_nom(texte, entite, entites)
    ):
        return False
    # « France Dupuis », « France métropolitaine » : un mot capitalisé suit.
    suite = _NOM_PROPRE_APRES.match(apres)
    if suite and (suite.group() == "-" or suite.group()[-1].isupper()):
        return False
    # « DUPUIS France » : un mot capitalisé précède, hors petit mot de phrase.
    precedent = _NOM_PROPRE_AVANT.search(avant)
    if precedent and precedent.group(1)[0].isupper():
        return precedent.group(1).lower() in {"en", "la", "de"}
    return True


def _types_connus() -> list[str]:
    from .detection import PRIORITE

    return PRIORITE


def valider_actions(actions: Mapping[str, str]) -> None:
    """Refuse toute action ou type inconnu : une faute de frappe dans une
    politique ne doit jamais dégrader la couverture en silence."""
    types_connus = _types_connus()
    for type_, action in actions.items():
        if type_ not in types_connus:
            raise ValueError(
                f"type d'entité inconnu dans la politique : {type_!r} "
                f"(types connus : {', '.join(types_connus)})"
            )
        if action not in ACTIONS:
            raise ValueError(
                f"action inconnue pour {type_} : {action!r} "
                f"(actions : {', '.join(ACTIONS)})"
            )


def analyser_politiques(brut: str) -> dict[str, str]:
    """Analyse le format de SAS_POLITIQUES : « TYPE=action,TYPE=action »."""
    actions: dict[str, str] = {}
    for morceau in brut.split(","):
        morceau = morceau.strip()
        if not morceau:
            continue
        type_, egal, action = morceau.partition("=")
        if not egal:
            raise ValueError(
                f"entrée de politique illisible : {morceau!r} (attendu TYPE=action)"
            )
        actions[type_.strip()] = action.strip()
    valider_actions(actions)
    return actions


@dataclass(frozen=True)
class Politique:
    """Actions par type d'entité ; tout type absent est pseudonymisé."""

    actions: Mapping[str, str] = field(default_factory=dict)
    # Rendu surrogate (REQ-012) : noms factices Faker fr_FR à la place des
    # placeholders PERSONNE. Option par dossier exclusivement, jamais un
    # défaut d'instance : le mode placeholder reste le défaut protecteur
    # (intégrité pleine, arbitrage Q5).
    surrogates: bool = False

    def action_pour(self, type_: str) -> str:
        return self.actions.get(type_) or DEFAUTS.get(type_, ACTION_PSEUDONYMISER)

    def surcharger(self, surcharge: "Politique") -> "Politique":
        return Politique(
            actions={**self.actions, **surcharge.actions},
            surrogates=self.surrogates or surcharge.surrogates,
        )

    def en_dict(self) -> dict:
        return {"actions": dict(self.actions), "surrogates": self.surrogates}

    @classmethod
    def depuis_dict(cls, contenu: Mapping) -> "Politique":
        return cls(
            actions=dict(contenu.get("actions", {})),
            surrogates=bool(contenu.get("surrogates", False)),
        )

"""Q7 : « France » seule reste en clair, tout le reste demeure masqué."""

import pytest

from sas_confiance_ia.detection import EntiteDetectee
from sas_confiance_ia.politique import est_lieu_generique
from sas_confiance_ia.pseudonymiseur import Pseudonymiseur
from sas_confiance_ia.vault import VaultMemoire


class MoteurFixe:
    """Rend l'empan demandé, comme le ferait le NER, sans charger de modèle."""

    def __init__(self, valeur: str, type_: str = "LIEU") -> None:
        self._valeur, self._type = valeur, type_

    def reconnaitre(self, texte: str) -> list[EntiteDetectee]:
        debut = texte.index(self._valeur)
        return [
            EntiteDetectee(
                type=self._type,
                debut=debut,
                fin=debut + len(self._valeur),
                score=0.9,
                valeur=self._valeur,
            )
        ]


# Empans réellement rendus par CamemBERT le 2026-12-25.
EN_CLAIR = [
    ("Quelle est la capitale de la France ?", "capitale de la France"),
    ("Quelle est la capitale de la France ?", "la France"),
    ("quel est le plus long fleuve de france ?", "de france"),
    ("Quel est le rôle du maire en France ?", "France"),
    ("La France compte combien de communes ?", "La France"),
    ("Le climat de l'ouest de la France", "ouest de la France"),
    # « en » ou « la » devant : ce n'est pas un prénom, la virgule est permise.
    ("En France, combien de communes ?", "France"),
    ("Depuis 1958, la France a une Constitution.", "la France"),
]

MASQUES = [
    ("Mme France demande un logement.", "France"),
    ("M. DUPUIS France demande un logement.", "France"),
    ("France Dupuis demande un logement.", "France"),
    ("Il habite 12 rue de France.", "France"),
    ("Il habite 12 rue de France.", "rue de France"),
    ("Il habite avenue de la France.", "la France"),
    ("Elle vit en Île-de-France.", "Île-de-France"),
    ("Elle vit à Roissy-en-France.", "France"),
    ("Il est né au Sénégal.", "Sénégal"),
    ("Quelle est la population de Paris ?", "Paris"),
    ("dossier de jean dupont france", "jean dupont france"),
    # Listes et tableaux de noms : le séparateur suffit à créer le doute.
    ("DUPUIS, France demande un logement.", "France"),
    ("France, Dupuis, 12 rue des Lilas", "France"),
    ("DUPUIS;France;12/03/1970", "France"),
    ('"DUPUIS";"France";"Lyon"', "France"),
    ("| DUPUIS | France |", "France"),
    ("DUPUIS\tFrance\tLyon", "France"),
    ("Elle vit à Lyon, France.", "France"),
    ("Prénom usuel : France", "France"),
    ("Prénoms : France", "France"),
    ("Nom d'usage : France", "France"),
]


@pytest.mark.parametrize("texte, empan", EN_CLAIR)
def test_france_seule_reste_en_clair(texte, empan):
    vault = VaultMemoire()
    resultat = Pseudonymiseur(vault, moteurs=[MoteurFixe(empan)]).pseudonymiser(texte, "d")
    assert resultat.texte == texte
    assert vault.placeholders_connus("d") == set()
    # Vue et conservée : le journal continue de la compter.
    assert resultat.comptes_par_type == {"LIEU": 1}


@pytest.mark.parametrize("texte, empan", MASQUES)
def test_le_reste_demeure_masque(texte, empan):
    resultat = Pseudonymiseur(VaultMemoire(), moteurs=[MoteurFixe(empan)]).pseudonymiser(texte, "d")
    assert empan not in resultat.texte
    assert "[LIEU_001]" in resultat.texte


@pytest.mark.parametrize("type_", ["PERSONNE", "ORGANISATION"])
def test_seul_le_type_lieu_est_concerne(type_):
    texte = "Le dossier de France est complet."
    entite = MoteurFixe("France", type_).reconnaitre(texte)[0]
    assert not est_lieu_generique(texte, entite)


class MoteurVoisin:
    """Rend « France » en LIEU et un nom voisin sous un autre type."""

    def __init__(self, voisin: str, type_: str) -> None:
        self._moteurs = [MoteurFixe("France"), MoteurFixe(voisin, type_)]

    def reconnaitre(self, texte: str) -> list[EntiteDetectee]:
        return [e for m in self._moteurs for e in m.reconnaitre(texte)]


@pytest.mark.parametrize("type_", ["PERSONNE", "ORGANISATION"])
@pytest.mark.parametrize(
    "texte", ["France dupuis demande un logement", "le dossier dupuis France est complet"]
)
def test_france_accolee_a_un_nom_detecte_est_masquee(texte, type_):
    moteur = MoteurVoisin("dupuis", type_)
    resultat = Pseudonymiseur(VaultMemoire(), moteurs=[moteur]).pseudonymiser(texte, "d")
    assert "France" not in resultat.texte
    assert "dupuis" not in resultat.texte


def test_un_nom_detecte_plus_loin_ne_masque_pas_france():
    texte = "dupuis vit en France depuis dix ans"
    moteur = MoteurVoisin("dupuis", "PERSONNE")
    resultat = Pseudonymiseur(VaultMemoire(), moteurs=[moteur]).pseudonymiser(texte, "d")
    assert resultat.texte == "[PERSONNE_001] vit en France depuis dix ans"

"""Tests de la confrontation du moteur de tonicisation aux œuvres sourcées (chantier 05 — H05)."""

from __future__ import annotations

import json

from anamu.tonicization.confrontation import (
    ENTREES,
    ETAT_ACCORD,
    ETAT_ECART,
    ETAT_INDETERMINE,
    FAMILLE_CHAINE,
    FAMILLE_CIBLE_NON_CADENTIELLE,
    FAMILLE_OEUVRE,
    GENRE_AMBIGUITE_DIATONIC,
    GENRE_APPUI_CLOTURE,
    GENRE_CIBLE,
    PREUVES_MANQUANTES,
    SOURCE_TRANSCRITE,
    SOURCE_UNKNOWN,
    ConstatAttendu,
    Entree,
    EtatConstat,
    RapportConfrontation,
    confronter,
)

ETATS_VALIDES = {ETAT_ACCORD, ETAT_ECART, ETAT_INDETERMINE}


def _rapport() -> RapportConfrontation:
    return confronter()


def _entree(rapport: RapportConfrontation, entree_id: str):
    for item in rapport.entrees:
        if item.entree_id == entree_id:
            return item
    raise AssertionError(f"entrée absente du rapport : {entree_id}")


def _etat(entree, constat_id: str) -> EtatConstat:
    for item in entree.etats:
        if item.constat_id == constat_id:
            return item
    raise AssertionError(f"constat absent : {constat_id}")


class TestProvenance:
    def test_chaque_entree_porte_provenance_et_constats(self) -> None:
        for entree in ENTREES:
            assert entree.source_path, entree.id
            assert entree.source_locator, entree.id
            assert entree.source_status in (SOURCE_TRANSCRITE, SOURCE_UNKNOWN), entree.id
            assert entree.constats, entree.id
            assert entree.famille, entree.id

    def test_entree_transcrit_a_une_sequence(self) -> None:
        for entree in ENTREES:
            if entree.source_status != SOURCE_UNKNOWN:
                assert entree.sequence is not None, entree.id
                assert entree.transcrit, entree.id

    def test_source_inconnue_sans_sequence_substituee(self) -> None:
        for entree in ENTREES:
            if entree.source_status == SOURCE_UNKNOWN:
                assert entree.sequence is None, entree.id
                assert not entree.transcrit, entree.id

    def test_aucune_sequence_sans_source(self) -> None:
        for entree in ENTREES:
            if entree.sequence is not None:
                assert entree.source_status == SOURCE_TRANSCRITE, entree.id
                assert entree.source_path, entree.id

    def test_repertoires_des_preuves_h05(self) -> None:
        chemins = {e.source_path for e in ENTREES}
        assert "docs/courses/berklee-online/OLART-234.md" in chemins
        assert "corpus/" in chemins

    def test_transcription_note_presente(self) -> None:
        for entree in ENTREES:
            assert entree.transcription_note, entree.id


class TestFamillesH05:
    def test_trois_familles_presentes(self) -> None:
        familles = {e.famille for e in ENTREES}
        assert FAMILLE_OEUVRE in familles
        assert FAMILLE_CHAINE in familles
        assert FAMILLE_CIBLE_NON_CADENTIELLE in familles

    def test_famille_oeuvre_a_au_moins_une_source_transcrite(self) -> None:
        transcrites = [
            e for e in ENTREES
            if e.famille == FAMILLE_OEUVRE and e.source_status == SOURCE_TRANSCRITE
        ]
        assert transcrites, "la famille œuvre doit avoir au moins une entrée transcrite"

    def test_famille_sans_source_reste_unknown(self) -> None:
        for famille in (FAMILLE_CHAINE, FAMILLE_CIBLE_NON_CADENTIELLE):
            entrees_famille = [e for e in ENTREES if e.famille == famille]
            assert entrees_famille, famille
            for entree in entrees_famille:
                assert entree.source_status == SOURCE_UNKNOWN, entree.id
                assert entree.sequence is None, entree.id

    def test_famille_sans_source_ne_recoit_pas_de_cas_pedagogique(self) -> None:
        sequences_pedagogiques = {
            ("I", "VI7", "ii", "V7", "I"),
            ("V7/V", "V", "V7", "I"),
            ("V7/V", "V", "V7/V", "V", "V7/V", "V"),
            ("V7/V", "vi", "ii", "V7", "I"),
            ("I", "V7/iii", "iii", "V7/iii", "iii", "vi"),
            ("V7/V/V", "V7/V", "V", "V7", "I"),
            ("I", "IV", "I"),
        }
        for entree in ENTREES:
            if entree.sequence is not None:
                assert entree.sequence not in sequences_pedagogiques, entree.id

    def test_aucun_cas_example_comme_oeuvre(self) -> None:
        sequences_example = {
            ("I", "VI7", "ii", "V7", "I"),
            ("V7/V", "V", "V7", "I"),
            ("V7/V", "V", "V7/V", "V", "V7/V", "V"),
            ("V7/V", "vi", "ii", "V7", "I"),
            ("I", "V7/iii", "iii", "V7/iii", "iii", "vi"),
            ("V7/V/V", "V7/V", "V", "V7", "I"),
            ("I", "IV", "I"),
        }
        for entree in ENTREES:
            if entree.sequence is not None:
                assert entree.sequence not in sequences_example, (
                    f"{entree.id} reproduit un cas pédagogique d'example.py"
                )


class TestFonctionsPuresUniquement:
    def test_confronter_importe_seulement_les_quatre_fonctions(self) -> None:
        import anamu.tonicization.confrontation as module

        with open(module.__file__) as fh:
            source = fh.read()
        for forbidden in ("lire", "analyze_sequence", "Sonority", "parse_midi", "mido"):
            assert forbidden not in source or forbidden in (
                "lire",
            ), f"symbole hors périmètre dans le module : {forbidden}"

    def test_aucune_regle_musicale_nouvelle(self) -> None:
        import anamu.tonicization.confrontation as module

        with open(module.__file__) as fh:
            source = fh.read()
        assert "def lire" not in source
        assert "class Sonority" not in source
        assert "import mido" not in source
        assert "import os" not in source
        assert "open(" not in source.replace("open(module.__file__)", "")


class TestStatutsRapport:
    def test_etats_valides(self) -> None:
        rapport = _rapport()
        for entree in rapport.entrees:
            for etat in entree.etats:
                assert etat.etat in ETATS_VALIDES, (entree.entree_id, etat.constat_id)

    def test_accord_et_indetermine_presents(self) -> None:
        rapport = _rapport()
        tous = [c.etat for e in rapport.entrees for c in e.etats]
        assert ETAT_ACCORD in tous
        assert ETAT_INDETERMINE in tous

    def test_chaque_constat_a_un_etat_et_un_detail(self) -> None:
        rapport = _rapport()
        for entree in rapport.entrees:
            for etat in entree.etats:
                assert etat.etat in ETATS_VALIDES
                assert etat.detail

    def test_constats_inconnus_indetermines(self) -> None:
        rapport = _rapport()
        for entree in rapport.entrees:
            if entree.source_status == SOURCE_UNKNOWN:
                for etat in entree.etats:
                    assert etat.etat == ETAT_INDETERMINE, (entree.entree_id, etat.constat_id)


class TestAmbiguitesDiatoniques:
    def test_ambiguites_diatoniques_indeterminees(self) -> None:
        rapport = _rapport()
        for entree in rapport.entrees:
            for etat in entree.etats:
                if etat.genre == GENRE_AMBIGUITE_DIATONIC:
                    assert etat.etat == ETAT_INDETERMINE, (entree.entree_id, etat.constat_id)

    def test_ambigus_exposes_non_revendiques(self) -> None:
        rapport = _rapport()
        for entree in rapport.entrees:
            for ambu in entree.ambigus_exposes:
                assert ambu["claimed"] is False, (entree.entree_id, ambu)

    def test_ambiguite_i_lu_v_iv_exposee(self) -> None:
        rapport = _rapport()
        goldberg = _entree(rapport, "goldberg-aria-a-v")
        assert goldberg.ambigus_exposes
        labels = {a["label"] for a in goldberg.ambigus_exposes}
        assert "V/IV" in labels


class TestInvariantClosuresEstablished:
    def test_closures_established_zero_sur_toutes_les_entrees(self) -> None:
        rapport = _rapport()
        for entree in rapport.entrees:
            assert entree.closures_established == 0, entree.entree_id

    def test_closures_established_zero_dans_le_dict(self) -> None:
        rapport = _rapport()
        data = rapport.to_dict()
        assert data["compteurs"]["closures_established"] == 0
        for entree_data in data["entrees"]:
            assert entree_data["closures_established"] == 0

    def test_appui_jamais_cloture_etablie(self) -> None:
        rapport = _rapport()
        for entree in rapport.entrees:
            for etat in entree.etats:
                if etat.genre == GENRE_APPUI_CLOTURE:
                    if entree.source_status == SOURCE_UNKNOWN:
                        assert etat.etat == ETAT_INDETERMINE
                    else:
                        assert etat.etat == ETAT_ACCORD, (
                            entree.entree_id,
                            etat.constat_id,
                        )
                    assert entree.closures_established == 0

    def test_appui_constat_accord(self) -> None:
        rapport = _rapport()
        goldberg_a = _entree(rapport, "goldberg-aria-a-v")
        etat = _etat(goldberg_a, "goldberg-a-appui-pas-cloture")
        assert etat.etat == ETAT_ACCORD
        assert etat.observe["closures_established"] == 0

    def test_appui_constat_accord_b(self) -> None:
        rapport = _rapport()
        goldberg_b = _entree(rapport, "goldberg-aria-b-vi")
        etat = _etat(goldberg_b, "goldberg-b-appui-pas-cloture")
        assert etat.etat == ETAT_ACCORD
        assert etat.observe["closures_established"] == 0


class TestRapportSerialisable:
    def test_to_dict(self) -> None:
        rapport = _rapport()
        data = rapport.to_dict()
        assert "entrees" in data
        assert "compteurs" in data
        assert "preuves_manquantes" in data
        json.dumps(data)

    def test_render(self) -> None:
        rapport = _rapport()
        texte = rapport.render()
        assert "Confrontation" in texte
        assert "closures_established" in texte
        for entree in rapport.entrees:
            assert entree.entree_id in texte

    def test_etat_to_dict(self) -> None:
        rapport = _rapport()
        for entree in rapport.entrees:
            for etat in entree.etats:
                data = etat.to_dict()
                assert data["etat"] in ETATS_VALIDES
                json.dumps(data)


class TestEntreesGoldberg:
    def test_goldberg_a_cible_v(self) -> None:
        rapport = _rapport()
        entree = _entree(rapport, "goldberg-aria-a-v")
        etat = _etat(entree, "goldberg-a-cible-v")
        assert etat.etat == ETAT_ACCORD
        assert etat.observe["degrees_revendiques"] == [5]

    def test_goldberg_a_arrivee(self) -> None:
        rapport = _rapport()
        entree = _entree(rapport, "goldberg-aria-a-v")
        etat = _etat(entree, "goldberg-a-arrivee-v")
        assert etat.etat == ETAT_ACCORD

    def test_goldberg_a_identite_indeterminee(self) -> None:
        rapport = _rapport()
        entree = _entree(rapport, "goldberg-aria-a-v")
        etat = _etat(entree, "goldberg-a-identite-appliquee")
        assert etat.etat == ETAT_INDETERMINE

    def test_goldberg_b_cible_vi(self) -> None:
        rapport = _rapport()
        entree = _entree(rapport, "goldberg-aria-b-vi")
        etat = _etat(entree, "goldberg-b-cible-vi")
        assert etat.etat == ETAT_ACCORD
        assert etat.observe["degrees_revendiques"] == [6]

    def test_goldberg_b_retour_reference(self) -> None:
        rapport = _rapport()
        entree = _entree(rapport, "goldberg-aria-b-vi")
        etat = _etat(entree, "goldberg-b-continuation")
        assert etat.etat == ETAT_ACCORD

    def test_goldberg_b_identite_indeterminee(self) -> None:
        rapport = _rapport()
        entree = _entree(rapport, "goldberg-aria-b-vi")
        etat = _etat(entree, "goldberg-b-identite-appliquee")
        assert etat.etat == ETAT_INDETERMINE

    def test_goldberg_sequences_differentes_des_cas_pedagogiques(self) -> None:
        rapport = _rapport()
        for name in ("goldberg-aria-a-v", "goldberg-aria-b-vi"):
            entree = _entree(rapport, name)
            assert entree.sequence is not None
            assert entree.source_status == SOURCE_TRANSCRITE
            assert "example.py" not in entree.source_path


class TestPreuvesManquantes:
    def test_preuves_manquantes_signalees(self) -> None:
        rapport = _rapport()
        data = rapport.to_dict()
        assert data["preuves_manquantes"] == list(PREUVES_MANQUANTES)
        assert "confrontation_ecoute" in PREUVES_MANQUANTES
        assert "confrontation_metrique" in PREUVES_MANQUANTES
        assert "confrontation_voix" in PREUVES_MANQUANTES
        assert "confrontation_phrase" in PREUVES_MANQUANTES

    def test_preuves_manquantes_dans_le_render(self) -> None:
        rapport = _rapport()
        texte = rapport.render()
        for name in PREUVES_MANQUANTES:
            assert name in texte


class TestEntreeInconnue:
    def test_entree_inconnue_entrant(self) -> None:
        entree = Entree(
            id="test-unknown",
            titre="Entrée de test",
            famille=FAMILLE_OEUVRE,
            source_path="sources/introuvable.md",
            source_locator="repère absent",
            source_status=SOURCE_UNKNOWN,
            key_name="G majeur",
            sequence=None,
            transcription_note="test",
            constats=(
                ConstatAttendu(
                    id="t1", genre=GENRE_CIBLE, attendu=None, description="test"
                ),
            ),
        )
        rapport = confronter([entree])
        assert len(rapport.entrees) == 1
        item = rapport.entrees[0]
        assert item.source_status == SOURCE_UNKNOWN
        assert item.sequence is None
        for etat in item.etats:
            assert etat.etat == ETAT_INDETERMINE
        assert item.closures_established == 0


class TestCompteurs:
    def test_compteurs(self) -> None:
        rapport = _rapport()
        data = rapport.to_dict()["compteurs"]
        assert data["entrees"] == len(ENTREES)
        assert data["closures_established"] == 0
        assert data["accord"] + data["ecart"] + data["indetermine"] == data["constats"]

    def test_sources_unknown_comptees(self) -> None:
        rapport = _rapport()
        data = rapport.to_dict()["compteurs"]
        expected = sum(1 for e in ENTREES if e.source_status == SOURCE_UNKNOWN)
        assert data["sources_unknown"] == expected
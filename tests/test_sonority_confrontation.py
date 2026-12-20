"""Tests de la confrontation du noyau de lecture aux references (chantier 01 — H01)."""

from __future__ import annotations

import json

from anamu.sonority.confrontation import (
    ETAT_ACCORD,
    ETAT_ECART,
    ETAT_INDETERMINE,
    EXTRAITS,
    GENRE_BASSE,
    GENRE_CHAINE,
    GENRE_COQUILLE,
    GENRE_FONDAMENTALE,
    GENRE_MOUVEMENT,
    GENRE_SANS_FONDAMENTALE,
    SOURCE_UNKNOWN,
    ConstatAttendu,
    EtatConstat,
    Extrait,
    RapportConfrontation,
    confronter,
)

ETATS_VALIDES = {ETAT_ACCORD, ETAT_ECART, ETAT_INDETERMINE}


def _rapport() -> RapportConfrontation:
    return confronter()


def _extrait(rapport: RapportConfrontation, extrait_id: str):
    for item in rapport.extraits:
        if item.extrait_id == extrait_id:
            return item
    raise AssertionError(f"extrait absent du rapport : {extrait_id}")


def _etat(extrait, constat_id: str) -> EtatConstat:
    for item in extrait.etats:
        if item.constat_id == constat_id:
            return item
    raise AssertionError(f"constat absent : {constat_id}")


class TestProvenance:
    def test_chaque_extrait_porte_provenance_et_constats(self) -> None:
        for extrait in EXTRAITS:
            assert extrait.source_path, extrait.id
            assert extrait.source_locator, extrait.id
            assert extrait.constats, extrait.id
            for constat in extrait.constats:
                assert constat.genre, constat.id
                assert constat.description, constat.id

    def test_extrait_transcrit_a_des_hauteurs(self) -> None:
        for extrait in EXTRAITS:
            if extrait.source_status != SOURCE_UNKNOWN:
                assert extrait.keys is not None, extrait.id
                assert len(extrait.keys) >= 1, extrait.id
                for keys in extrait.keys:
                    assert len(keys) >= 1, extrait.id

    def test_source_inaccessible_declaree_unknown_sans_extrait_substitue(self) -> None:
        unknown = [e for e in EXTRAITS if e.source_status == SOURCE_UNKNOWN]
        assert unknown, "au moins une source inaccessible doit etre declaree UNKNOWN"
        for extrait in unknown:
            assert extrait.keys is None, extrait.id
            assert not extrait.transcrit
            # aucun extrait substitue : pas de hauteur fabriquee
            assert extrait.transcription_note, extrait.id

    def test_unknown_dans_le_rapport_sans_lecture_rejouee(self) -> None:
        rapport = _rapport()
        for item in rapport.extraits:
            if item.source_status != SOURCE_UNKNOWN:
                continue
            assert item.lectures_observees == ()
            assert item.sequence_observee is None
            for etat in item.etats:
                assert etat.etat == ETAT_INDETERMINE
                assert etat.observe == {
                    "lecture_rejouee": False,
                    "source_status": SOURCE_UNKNOWN,
                }
                assert "aucune lecture rejouee" in etat.detail

    def test_repertoires_des_preuves_h01(self) -> None:
        chemins = {e.source_path for e in EXTRAITS}
        assert "analysis/examples/jazz-voicings-execution.md" in chemins
        assert "docs/courses/berklee/CM-211.md" in chemins


class TestEtatsDesConstats:
    def test_chaque_constat_a_un_etat_et_une_lecture_observee(self) -> None:
        rapport = _rapport()
        total = 0
        for item in rapport.extraits:
            assert item.etats, item.extrait_id
            for etat in item.etats:
                total += 1
                assert etat.etat in ETATS_VALIDES
                assert etat.constat_id
                assert etat.detail
                assert etat.observe is not None
                if item.source_status != SOURCE_UNKNOWN:
                    # lecture du noyau exposee pour chaque constat rejoue
                    assert item.lectures_observees or item.sequence_observee is not None
        assert total == sum(len(e.constats) for e in EXTRAITS)

    def test_chaque_etat_rattache_son_constat_attendu(self) -> None:
        rapport = _rapport()
        attendus = {c.id: c for e in EXTRAITS for c in e.constats}
        for item in rapport.extraits:
            for etat in item.etats:
                source = attendus[etat.constat_id]
                assert etat.genre == source.genre
                assert etat.attendu == source.attendu


class TestExtraitsJazz:
    def test_coquille_quinte_omise_g13(self) -> None:
        etat = _etat(_extrait(_rapport(), "jazz-g13-grille"), "g13-coquille-quinte-omise")
        assert etat.genre == GENRE_COQUILLE
        assert etat.etat == ETAT_ACCORD
        assert etat.observe["tous_coquille_quinte_omise"] is True
        assert [7] in etat.observe["missing_core"]

    def test_coquille_quinte_omise_arrivee_c(self) -> None:
        etat = _etat(_extrait(_rapport(), "jazz-c-sans-quinte"), "c-coquille-quinte-omise")
        assert etat.genre == GENRE_COQUILLE
        assert etat.etat == ETAT_ACCORD
        assert etat.observe["tous_coquille_quinte_omise"] is True

    def test_accord_sans_fondamentale(self) -> None:
        etat = _etat(
            _extrait(_rapport(), "jazz-couche-guides-rootless"), "guides-sans-fondamentale"
        )
        assert etat.genre == GENRE_SANS_FONDAMENTALE
        assert etat.etat == ETAT_ACCORD
        assert etat.observe["tous_sans_fondamentale"] is True
        assert etat.observe["rootless_flags"] == [True] * len(etat.observe["rootless_flags"])

    def test_basses_observees(self) -> None:
        rapport = _rapport()
        etat_g = _etat(_extrait(rapport, "jazz-g13-grille"), "g13-basse-observee")
        assert etat_g.genre == GENRE_BASSE
        assert etat_g.etat == ETAT_ACCORD
        assert etat_g.attendu == 7
        assert etat_g.observe["bass_pc"] == 7
        assert etat_g.observe["bass_key"] == 43

        etat_c = _etat(_extrait(rapport, "jazz-c-sans-quinte"), "c-basse-observee")
        assert etat_c.genre == GENRE_BASSE
        assert etat_c.etat == ETAT_ACCORD
        assert etat_c.attendu == 0
        assert etat_c.observe["bass_key"] == 48

    def test_extraits_jazz_couvrent_coquilles_rootless_et_basses(self) -> None:
        genres = {
            c.genre
            for e in EXTRAITS
            if e.id.startswith("jazz-")
            for c in e.constats
        }
        assert GENRE_COQUILLE in genres
        assert GENRE_SANS_FONDAMENTALE in genres
        assert GENRE_BASSE in genres


class TestExtraitBach:
    def test_chaine_de_renversements_et_mouvement_de_basse(self) -> None:
        extrait = _extrait(_rapport(), "bach-bwv846-m1-4")
        genres = {c.genre for c in extrait.etats}
        assert GENRE_CHAINE in genres
        assert GENRE_MOUVEMENT in genres

    def test_mouvement_de_basse_accord(self) -> None:
        etat = _etat(_extrait(_rapport(), "bach-bwv846-m1-4"), "bwv846-mouvement-basse")
        assert etat.genre == GENRE_MOUVEMENT
        assert etat.etat == ETAT_ACCORD
        assert etat.attendu == (0, 0, 11, 0)
        assert etat.observe["bass_pcs"] == [0, 0, 11, 0]
        assert etat.observe["bass_motion"] == [0, -1, 1]

    def test_chaine_renversements_expose_les_pas(self) -> None:
        etat = _etat(_extrait(_rapport(), "bach-bwv846-m1-4"), "bwv846-chaine-renversements")
        assert etat.genre == GENRE_CHAINE
        assert etat.attendu == ("fondamentale", "4/2", "6/5", "fondamentale")
        pas = etat.observe["pas"]
        assert [p["index"] for p in pas] == [0, 1, 2, 3]
        assert etat.observe["figure_pattern_observe"] == [
            "fondamentale",
            "4/2",
            "6/5",
            "fondamentale",
        ]

    def test_bach_basses_et_collections(self) -> None:
        extrait = _extrait(_rapport(), "bach-bwv846-m1-4")
        assert extrait.source_path == "docs/courses/berklee/CM-211.md"
        assert "BWV 846" in extrait.source_locator
        assert len(extrait.lectures_observees) == 4
        basses = [item["bass_pc"] for item in extrait.lectures_observees]
        assert basses == [0, 0, 11, 0]


class TestAmbiguitesExposees:
    def test_ambiguite_c_maj_aug_reste_indetermine(self) -> None:
        # do–mi sans quinte : maj et aug ex aequo — jamais tranche pour faire
        # coincider l'attendu « maj » de la source
        etat = _etat(_extrait(_rapport(), "jazz-c-sans-quinte"), "c-fondamentale")
        assert etat.genre == GENRE_FONDAMENTALE
        assert etat.etat == ETAT_INDETERMINE
        assert etat.observe["nb_ex_aequo"] == 2
        assert etat.observe["attendu_parmi_ex_aequo"] is True
        qualites = {c["quality"] for c in etat.observe["candidats"]}
        assert qualites == {"maj", "aug"}
        assert "jamais tranchee silencieusement" in etat.detail

    def test_ambiguite_couche_guides_reste_indetermine(self) -> None:
        etat = _etat(
            _extrait(_rapport(), "jazz-couche-guides-rootless"), "guides-fondamentale"
        )
        assert etat.etat == ETAT_INDETERMINE
        assert etat.observe["nb_ex_aequo"] == 6
        # la lecture attendue (sol dom7) est parmi les candidats, non unique
        assert etat.observe["attendu_parmi_ex_aequo"] is True
        racines = {c["root"] for c in etat.observe["candidats"]}
        assert 7 in racines
        assert len(racines) > 1

    def test_ambiguite_bach_pas_2_reste_indetermine(self) -> None:
        # ré–fa–la–do au-dessus de do : Dm7/C (4/2) et F6/C (4/3) ex aequo
        etat = _etat(_extrait(_rapport(), "bach-bwv846-m1-4"), "bwv846-chaine-renversements")
        assert etat.etat == ETAT_INDETERMINE
        assert etat.observe["pas_ambigus"] == [1]
        pas = etat.observe["pas"][1]
        assert set(pas["figures_ex_aequo"]) == {"4/2", "4/3"}
        assert pas["etat"] == ETAT_INDETERMINE
        # les autres pas restent observes sans etre tranches pour le pas ambigu
        assert etat.observe["pas"][0]["etat"] == ETAT_ACCORD
        assert etat.observe["pas"][2]["etat"] == ETAT_ACCORD
        assert etat.observe["pas"][3]["etat"] == ETAT_ACCORD

    def test_aucune_ambiguite_tranchee_vers_l_attendu(self) -> None:
        rapport = _rapport()
        for item in rapport.extraits:
            for etat in item.etats:
                if etat.etat != ETAT_INDETERMINE:
                    continue
                if item.source_status == SOURCE_UNKNOWN:
                    continue
                observe = etat.observe
                if isinstance(observe, dict) and "nb_ex_aequo" in observe:
                    assert observe["nb_ex_aequo"] > 1
                    assert "jamais tranchee silencieusement" in etat.detail


class TestRapport:
    def test_rapport_serialisable(self) -> None:
        data = _rapport().to_dict()
        texte = json.dumps(data, ensure_ascii=False)
        assert texte
        assert "extraits" in data
        assert "compteurs" in data
        compteurs = data["compteurs"]
        assert compteurs["extraits"] == len(EXTRAITS)
        assert compteurs["constats"] == sum(len(e.constats) for e in EXTRAITS)
        assert compteurs["accord"] + compteurs["ecart"] + compteurs["indetermine"] == (
            compteurs["constats"]
        )
        assert compteurs["sources_unknown"] >= 1

    def test_rapport_rendable_en_texte(self) -> None:
        texte = _rapport().render()
        assert texte
        assert "Confrontation" in texte
        for extrait in EXTRAITS:
            assert extrait.id in texte
            assert extrait.source_path in texte
        assert "accord" in texte
        assert "indetermine" in texte
        assert "UNKNOWN" in texte

    def test_etats_presents_pour_tous_les_constats(self) -> None:
        data = _rapport().to_dict()
        for item in data["extraits"]:
            assert item["etats"], item["extrait_id"]
            for etat in item["etats"]:
                assert etat["etat"] in ETATS_VALIDES
                assert "attendu" in etat
                assert "observe" in etat

    def test_extrait_inconnu_entrant(self) -> None:
        # une entree UNKNOWN construite ad hoc reste sans lecture et sans substitut
        extrait = Extrait(
            id="test-unknown",
            titre="test",
            source_path="sources/introuvable.md",
            source_locator="repere absent",
            source_status=SOURCE_UNKNOWN,
            keys=None,
            transcription_note="absente",
            constats=(
                ConstatAttendu(
                    id="test-unknown-constat",
                    genre=GENRE_MOUVEMENT,
                    attendu=(0,),
                    description="constat non rejoue",
                ),
            ),
        )
        rapport = confronter([extrait])
        item = _extrait(rapport, "test-unknown")
        assert item.source_status == SOURCE_UNKNOWN
        assert item.lectures_observees == ()
        assert _etat(item, "test-unknown-constat").etat == ETAT_INDETERMINE


class TestConstatsReels:
    def test_au_moins_un_accord_et_un_indetermine(self) -> None:
        compteurs = _rapport().to_dict()["compteurs"]
        assert compteurs["accord"] >= 1
        assert compteurs["indetermine"] >= 1

    def test_aucun_ecart_masque(self) -> None:
        # tous les constats sont exprimes, aucun retire du rapport
        rapport = _rapport()
        exprimes = {e.constat_id for item in rapport.extraits for e in item.etats}
        attendus = {c.id for e in EXTRAITS for c in e.constats}
        assert exprimes == attendus

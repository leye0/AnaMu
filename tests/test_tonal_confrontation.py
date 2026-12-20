"""Confrontation du pipeline de modulation aux constats datés — H06.f.

Cas sourcés CM-212, MTE-1221 et OLART-234 : provenance des rapports datés,
comparaison régions / jonctions / confirmations / forme avec statuts explicites,
aucun pivot diatonique fabriqué (do mineur → ré♭), aucune juxtaposition fondée
sur un silence (OLART-234), alignement de forme ``no_data``, limites déclarées
non couvertes et rendu déterministe.
"""

import pytest

from anamu.tonal.confrontation import (
    CAS,
    ETAT_ACCORD,
    ETAT_ECART,
    ETAT_INCONNU,
    ETAT_NON_COVERT,
    ETATS_VALIDES,
    GENRE_APPUI_REPETE,
    GENRE_ARRIVEE,
    GENRE_COQUILLE,
    GENRE_FORME,
    GENRE_JONCTION,
    GENRE_LECTURE_DOUBLE,
    GENRE_REGION,
    GENRE_SILENCE,
    LIMITES_NON_COUVERTES,
    RAPPORT_ANCRAGES,
    RAPPORT_CONTEXTE,
    RAPPORT_INSTALLATION,
    RAPPORTS_DATES,
    EtatConstat,
    confronter,
)
from anamu.tonal.modulation import COMMON_CHORD, JUXTAPOSITION, NO_DATA

RAPPORTS = {RAPPORT_INSTALLATION, RAPPORT_CONTEXTE, RAPPORT_ANCRAGES}


def _cas(cas_id: str):
    return next(c for c in CAS if c.id == cas_id)


def _rapport_cas(rapport, cas_id: str):
    return next(c for c in rapport.cas if c.cas_id == cas_id)


def _etat(rapport, constat_id: str) -> EtatConstat:
    for item in rapport.cas:
        for etat in item.etats:
            if etat.constat_id == constat_id:
                return etat
        for sequence in item.sequences:
            for etat in sequence.etats:
                if etat.constat_id == constat_id:
                    return etat
    raise AssertionError(f"constat inconnu: {constat_id}")


# --------------------------------------------------------------------------- #
# AC1 — cas sourcés, provenance des rapports datés, aucun matériel ajouté
# --------------------------------------------------------------------------- #


def test_les_trois_cas_existent_comme_sequences_sourcees():
    assert {c.id for c in CAS} == {"CM-212", "MTE-1221", "OLART-234"}
    for cas in CAS:
        assert cas.sequences, cas.id
        for sequence in cas.sequences:
            assert sequence.evenements, sequence.id
            assert sequence.symboles, sequence.id
            assert sequence.source_path in RAPPORTS, sequence.id
            assert sequence.source_locator, sequence.id
            assert sequence.transcription_note, sequence.id


def test_chaque_constat_renvoie_a_un_rapport_date():
    for cas in CAS:
        constats = list(cas.constats)
        for sequence in cas.sequences:
            constats.extend(sequence.constats)
        assert constats, cas.id
        for constat in constats:
            assert constat.source_path in RAPPORTS, constat.id
            assert constat.source_date, constat.id
            assert constat.source_locator, constat.id


def test_aucun_materiel_non_atteste_dans_les_sequences():
    # Seuls les accords nommés dans les rapports cités apparaissent.
    attestes = {"Am7", "D7", "G", "C", "Ab7", "Db", "Dm", "Cm"}
    for cas in CAS:
        for sequence in cas.sequences:
            for event in sequence.evenements:
                assert event.source_path in RAPPORTS, (sequence.id, event.nom)
                if event.symbole is not None:
                    assert event.symbole in attestes, event.symbole
    # Les événements sans symbole (lectures IV/V d'OLART-234) restent sans symbole.
    olart = _cas("OLART-234").sequences[0]
    sans_symbole = [e for e in olart.evenements if e.symbole is None]
    assert {e.tick for e in sans_symbole} == {13920, 14880}
    assert all(e.lecture == "IV de ré mineur / V de do mineur" for e in sans_symbole)


def test_sequences_transcrites_avec_les_arrivees_dattes():
    assert _cas("CM-212").sequences[0].symboles == ("Am7", "D7", "G", "C", "C", "C")
    assert _cas("CM-212").sequences[1].symboles == ("C", "Am7", "D7", "G", "G", "G")
    assert _cas("MTE-1221").sequences[0].symboles == ("Ab7", "Db", "Db")
    assert _cas("OLART-234").sequences[0].symboles == ("Dm", "Dm", "Dm", "Cm")
    ticks_b = {e.tick for e in _cas("CM-212").sequences[1].evenements}
    assert {44160, 51840, 61440} <= ticks_b
    ticks_olart = {e.tick for e in _cas("OLART-234").sequences[0].evenements}
    assert {2880, 5760, 12480, 15360, 19200} <= ticks_olart


def test_retour_olart_conserve_hors_bloc():
    olart = _cas("OLART-234").sequences[0]
    retours = [e for e in olart.evenements if e.tick == 19200]
    assert len(retours) == 1
    assert retours[0].hors_bloc
    assert retours[0].symbole == "Dm"
    assert 19200 not in olart.positions((19200,))


# --------------------------------------------------------------------------- #
# AC2 — comparaison des quatre dimensions avec statuts explicites
# --------------------------------------------------------------------------- #


def test_chaque_constat_a_un_statut_explicite_valide():
    rapport = confronter()
    for item in rapport.cas:
        assert item.sequences, item.cas_id
        for sequence in item.sequences:
            # Les quatre dimensions sont présentes dans le rapport de séquence.
            assert sequence.regions_observees, sequence.sequence_id
            assert sequence.confirmations is not None
            assert sequence.forme["status"] == NO_DATA
            for etat in sequence.etats:
                assert etat.etat in ETATS_VALIDES, etat.constat_id
                assert etat.detail, etat.constat_id
        for etat in item.etats:
            assert etat.etat in ETATS_VALIDES, etat.constat_id


def test_chaque_cas_compare_les_quatre_dimensions():
    rapport = confronter()
    genres_par_cas = {"CM-212": set(), "MTE-1221": set(), "OLART-234": set()}
    for item in rapport.cas:
        for etat in item.etats:
            genres_par_cas[item.cas_id].add(etat.genre)
        for sequence in item.sequences:
            for etat in sequence.etats:
                genres_par_cas[item.cas_id].add(etat.genre)
    for cas_id, genres in genres_par_cas.items():
        # Commun aux trois cas : régions, forme, et au moins un constat
        # d'appuis/arrivées documentées.
        assert GENRE_REGION in genres, cas_id
        assert genres & {GENRE_APPUI_REPETE, GENRE_ARRIVEE}, cas_id
        assert GENRE_FORME in genres, cas_id
    # Jonctions typées : comparées dans les trois cas.
    assert GENRE_JONCTION in genres_par_cas["CM-212"]
    assert GENRE_JONCTION in genres_par_cas["MTE-1221"]
    assert GENRE_JONCTION in genres_par_cas["OLART-234"]


def test_double_lecture_am7_accord():
    rapport = confronter()
    etat = _etat(rapport, "cm212-lecture-am7")
    assert etat.genre == GENRE_LECTURE_DOUBLE
    assert etat.etat == ETAT_ACCORD
    assert etat.observe["libelles"] == ["vi7", "ii7"]
    assert etat.observe["kind"] == COMMON_CHORD
    assert etat.observe["certifie"] is False


def test_appuis_repetes_sol_et_re_flat_accord():
    rapport = confronter()
    assert _etat(rapport, "cm212b-appuis-repetes").etat == ETAT_ACCORD
    assert _etat(rapport, "mte-appuis-repetes").etat == ETAT_ACCORD
    assert _etat(rapport, "cm212a-appuis-repetes").etat == ETAT_ACCORD
    etat_g = _etat(rapport, "cm212b-appuis-repetes")
    assert "window" in etat_g.observe["echelles_confirmees"]


def test_regions_documentées_confirmées():
    rapport = confronter()
    assert _etat(rapport, "cm212b-region").etat == ETAT_ACCORD
    assert _etat(rapport, "olart-region").etat == ETAT_ACCORD
    # Le pôle do mineur de MTE-1221 n'est nommé par aucun accord : inconnu.
    assert _etat(rapport, "mte-region").etat == ETAT_INCONNU


def test_constats_sans_symbole_inconnus():
    rapport = confronter()
    # Lectures IV de ré mineur / V de do mineur : transcrites, non rejouées.
    etat = _etat(rapport, "olart-lectures-communes")
    assert etat.etat == ETAT_INCONNU
    assert etat.observe["symbole"] is None
    assert list(etat.observe["ticks"]) == [13920, 14880]


# --------------------------------------------------------------------------- #
# AC3 — aucun pivot diatonique fabriqué ; aucune juxtaposition sur silence
# --------------------------------------------------------------------------- #


def test_mte_aucun_accord_commun_ni_pivot_diatonique():
    rapport = confronter()
    etat = _etat(rapport, "mte-sans-accord-commun")
    assert etat.etat == ETAT_ACCORD
    assert etat.observe["accords_communs"] == []
    item = _rapport_cas(rapport, "MTE-1221")
    for sequence in item.sequences:
        for reading in sequence.lectures_doubles:
            assert reading.kind != COMMON_CHORD
            assert reading.is_pivot is False
            assert reading.certifie is False
        for junction in sequence.jonctions:
            assert not junction.retenue or junction.kind_noyau != "imbrication"


def test_mte_aucune_jonction_chromatique_qualifiee():
    rapport = confronter()
    etat = _etat(rapport, "mte-sans-jonction-chromatique")
    # La condition étroite (même cardinalité) n'est pas implémentée par le noyau.
    assert etat.etat == ETAT_NON_COVERT
    assert etat.observe["dominantes_appliquees"] == ["Ab7"]
    item = _rapport_cas(rapport, "MTE-1221")
    for sequence in item.sequences:
        for junction in sequence.jonctions:
            assert not (junction.retenue and junction.kind_noyau == "chromatic_junction")


def test_olart_aucune_juxtaposition_fondee_sur_un_silence():
    rapport = confronter()
    etat = _etat(rapport, "olart-silence")
    assert etat.genre == GENRE_SILENCE
    assert etat.etat == ETAT_ACCORD
    assert etat.observe["juxtapositions_etablies"] == 0
    assert etat.observe["juxtapositions_fondees_sur_silence"] == 0
    item = _rapport_cas(rapport, "OLART-234")
    assert item.sequences[0].juxtapositions_etablies == ()
    for sequence in item.sequences:
        for junction in sequence.jonctions:
            assert not junction.retenue or junction.kind_noyau != JUXTAPOSITION
    assert _etat(rapport, "olart-jonction").etat == ETAT_ACCORD


def test_aucune_certification_de_pivot_dans_aucun_cas():
    rapport = confronter()
    assert _etat(rapport, "cm212-aucun-pivot-certain").etat == ETAT_ACCORD
    data = rapport.to_dict()
    for item_data in data["cas"]:
        for sequence_data in item_data["sequences"]:
            for reading in sequence_data["lectures_doubles"]:
                assert reading["certifie"] is False


# --------------------------------------------------------------------------- #
# AC4 — forme no_data et frontières candidates non promues
# --------------------------------------------------------------------------- #


def test_forme_non_documentee_no_data_toutes_sequences():
    rapport = confronter()
    for item in rapport.cas:
        assert item.forme_documentee is False
        for sequence in item.sequences:
            assert sequence.forme["status"] == NO_DATA
        # Le constat de forme de cas confirme l'alignement no_data.
        formes = [e for e in item.etats if e.genre == GENRE_FORME]
        assert formes and all(e.etat == ETAT_ACCORD for e in formes)


def test_separations_de_blocs_candidates_non_promues():
    rapport = confronter()
    for item in rapport.cas:
        for separation in item.separations_de_blocs:
            assert separation["promue"] is False
        for sequence in item.sequences:
            for candidate in sequence.frontieres_candidates:
                assert candidate["promue"] is False
    # CM-212 et OLART-234 documentent une séparation de bloc / une rupture.
    assert _rapport_cas(rapport, "CM-212").separations_de_blocs
    assert _rapport_cas(rapport, "OLART-234").separations_de_blocs


# --------------------------------------------------------------------------- #
# AC5 — limites déclarées non couvertes, sans constat inventé
# --------------------------------------------------------------------------- #


def test_limites_non_couvertes_declarees():
    assert set(LIMITES_NON_COUVERTES) == {
        "perception",
        "graphie",
        "rythme_harmonique",
        "validation_tradition_distincte",
        "extraction_midi_partition_worktree",
    }
    rapport = confronter()
    assert {limite.nom for limite in rapport.limites} == set(LIMITES_NON_COUVERTES)
    for limite in rapport.limites:
        assert limite.statut == ETAT_NON_COVERT
        assert limite.motif


def test_coquilles_sans_quinte_non_couvertes_sans_quinte_ajoutee():
    rapport = confronter()
    for constat_id in ("mte-arrivee-sans-quinte", "olart-sans-quinte"):
        etat = _etat(rapport, constat_id)
        assert etat.genre == GENRE_COQUILLE
        assert etat.etat == ETAT_NON_COVERT
        assert etat.observe["quinte_ajoutee"] is False


def test_limites_presentes_dans_le_rendu_sans_constat_invente():
    texte = confronter().render()
    for nom in LIMITES_NON_COUVERTES:
        assert nom in texte
    assert "Limites non couvertes" in texte


# --------------------------------------------------------------------------- #
# AC6 — rendu déterministe
# --------------------------------------------------------------------------- #


def test_rendu_deterministe():
    premier = confronter()
    deuxième = confronter()
    assert premier.render() == deuxième.render()
    assert premier.lines() == deuxième.lines()
    assert premier.to_dict() == deuxième.to_dict()
    # Mêmes entrées, mêmes lignes : le rendu ne dépend d'aucun état global.
    assert premier.render() == confronter().render()


def test_to_dict_serialisable_et_compteurs_coherents():
    import json

    rapport = confronter()
    data = rapport.to_dict()
    json.dumps(data, ensure_ascii=False)  # ne lève pas
    compteurs = data["compteurs"]
    assert compteurs["cas"] == 3
    assert compteurs["juxtapositions_etablies"] == 0
    total = (
        compteurs[ETAT_ACCORD]
        + compteurs[ETAT_ECART]
        + compteurs[ETAT_NON_COVERT]
        + compteurs[ETAT_INCONNU]
    )
    assert total == compteurs["constats"]


def test_render_contient_les_attendus_historiques():
    texte = confronter().render()
    # Double lecture Am7 vi7/ii7.
    assert "vi7→ii7" in texte
    # Arrivees documentées.
    assert "44160" in texte and "15360" in texte
    # Lectures IV/V d'OLART-234 transcrites.
    assert "IV de ré mineur" in texte
    # Règle de silence.
    assert "un silence ne suffit pas à établir une juxtaposition" in texte
    # Forme no_data.
    assert "no_data" in texte


def test_statuts_globaux_coherents():
    rapport = confronter()
    # Aucun écart produit : les constats vérifiables sont confirmés ou
    # explicitement inconnu / non_couvert, jamais tranchés silencieusement.
    data = rapport.to_dict()
    assert data["compteurs"][ETAT_ECART] == 0
    assert data["compteurs"][ETAT_ACCORD] >= 20
    assert data["compteurs"][ETAT_NON_COVERT] >= 3
    assert data["compteurs"][ETAT_INCONNU] >= 2


@pytest.mark.parametrize("cas_id", ["CM-212", "MTE-1221", "OLART-234"])
def test_chaque_cas_a_au_moins_un_constat_par_dimension_clé(cas_id):
    cas = _cas(cas_id)
    constats = list(cas.constats)
    for sequence in cas.sequences:
        constats.extend(sequence.constats)
    genres = {c.genre for c in constats}
    assert GENRE_REGION in genres
    assert genres & {GENRE_APPUI_REPETE, GENRE_ARRIVEE}
    assert GENRE_FORME in {c.genre for c in cas.constats}

"""Contrat d'intention de composition depuis un prompt (chantier 41 / r32).

Une demande en langage naturel est traduite en un ``Intent`` compositionnel
déclaratif, validé champ par champ par le noyau d'AnaMu. Le LLM est un
adaptateur optionnel : il ne produit jamais de notes, seulement un candidat
JSON au même schéma que la voie structurée déterministe. Toute sortie hors
schéma est rejetée explicitement avec motifs, jamais exécutée.

Sans aucune configuration LLM (ni variables ``ANAMU_LLM_*`` ni fichier
``.env``), l'adaptateur est absent, seul le chemin structuré fonctionne et
l'absence est signalée explicitement (jamais d'échec silencieux).

Configuration (noms seuls dans ``.env.example`` à la racine du dépôt) :
``ANAMU_LLM_PROVIDER``, ``ANAMU_LLM_MODEL``, ``ANAMU_LLM_BASE_URL``,
``ANAMU_LLM_API_KEY``, ``ANAMU_LLM_API_VERSION``, ``ANAMU_LLM_TIMEOUT_SECONDS``.
Ordre de recherche des fichiers ``.env`` : racine du dépôt, puis répertoire
courant ; les variables du processus ont priorité sur les fichiers. Le
fichier ``.env`` est gitignoré, jamais commité ni journalisé : aucune valeur
de secret, aucun prompt en clair n'apparaissent dans les rapports ou les
messages d'erreur — seuls le fournisseur/modèle/version et le haché du
prompt envoyé sont consignés.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping, Optional, Sequence

SCHEMA_VERSION = "1.0"
ADAPTER_VERSION = "1.0"

ENV_PROVIDER = "ANAMU_LLM_PROVIDER"
ENV_MODEL = "ANAMU_LLM_MODEL"
ENV_BASE_URL = "ANAMU_LLM_BASE_URL"
ENV_API_KEY = "ANAMU_LLM_API_KEY"
ENV_API_VERSION = "ANAMU_LLM_API_VERSION"
ENV_TIMEOUT = "ANAMU_LLM_TIMEOUT_SECONDS"
ENV_NAMES = (ENV_PROVIDER, ENV_MODEL, ENV_BASE_URL, ENV_API_KEY, ENV_API_VERSION, ENV_TIMEOUT)

FORMS = frozenset({
    "aba", "aaba", "binary", "free", "fugue", "minuet", "rondo", "sonata", "song",
    "song_alternative",
    "strophic", "ternary", "theme_and_variations", "through_composed",
    "samba_intro_theme_variation_retour",
})

INSTRUMENTS = frozenset({
    "bassoon", "cello", "choir", "clarinet", "double_bass", "flute",
    "guitar", "harp", "horn", "oboe", "organ", "percussion", "piano",
    "timpani", "trombone", "trumpet", "tuba", "viola", "violin", "drums",
    "voice_alto", "voice_bass", "voice_soprano", "voice_tenor",
})

MODES = frozenset({
    "aeolian", "dorian", "ionian", "locrian", "lydian", "major", "minor",
    "mixolydian", "phrygian",
})

# Forme canonique (dièses) pour chaque orthographe admise.
TONICS = {
    "C": "C", "C#": "C#", "DB": "C#", "D": "D", "D#": "D#", "EB": "D#",
    "E": "E", "F": "F", "F#": "F#", "GB": "F#", "G": "G", "G#": "G#",
    "AB": "G#", "A": "A", "A#": "A#", "BB": "A#", "B": "B",
}

TRAITS = frozenset({
    "cadence_authentique", "cadence_plagale", "contrepoint", "imitation",
    "modulation", "point_de_pedale", "reprise_du_theme", "sequence",
    "variation_thematique",
})

INTENT_FIELDS = (
    "schema_version", "style_frame", "form", "instrumentation", "duration",
    "tonality", "desired_motifs_traits", "constraints", "lockings",
    "acceptance_criteria",
)
DURATION_FIELDS = ("target_seconds", "tolerance_seconds", "bars")
TONALITY_FIELDS = ("tonic", "mode")
LOCKABLE_FIELDS = frozenset(INTENT_FIELDS) - {"schema_version"}
OPTIONAL_FIELDS = ("desired_motifs_traits", "constraints", "lockings")

MAX_TEXT = 200
MAX_PROMPT_CHARS = 20_000
MAX_RESPONSE_BYTES = 1_000_000
DEFAULT_TIMEOUT_SECONDS = 30.0
MAX_TIMEOUT_SECONDS = 120.0
# Réessais bornés (chantier 45) : 1 essai initial + au plus 2 réessais.
MAX_ATTEMPTS = 3
DEFAULT_TEMPERATURE = 0.0
MAX_TEMPERATURE = 1.0
# Sortie brute consignée par essai : tronquée à ce plafond explicite
# (son sha256 et sa longueur d'origine sont toujours consignés).
MAX_ATTEMPT_OUTPUT_CHARS = 2000
MAX_DURATION_SECONDS = 7200.0
MAX_STYLE_FRAME_CHARS = 120
MAX_BARS = 10000
MAX_MOTIF_CHARS = 80

_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


class IntentRejected(ValueError):
    """Candidat (structuré ou LLM) hors schéma : motifs explicites, rien n'est exécuté."""

    def __init__(self, errors: Sequence[str], report: Optional["RunReport"] = None) -> None:
        self.errors = list(errors)
        self.report = report
        super().__init__("Intent rejeté : " + "; ".join(self.errors))


class LLMUnavailable(RuntimeError):
    """Aucun LLM configuré et aucun Intent structuré fourni : signalement explicite."""

    def __init__(self, message: str, status: Optional[dict[str, Any]] = None) -> None:
        self.status = status
        super().__init__(message)


@dataclass(frozen=True)
class Intent:
    style_frame: str
    form: str
    instrumentation: tuple[str, ...]
    duration: Mapping[str, Any]
    tonality: Mapping[str, Any]
    desired_motifs_traits: tuple[str, ...]
    constraints: tuple[str, ...]
    lockings: Mapping[str, Any]
    acceptance_criteria: tuple[str, ...]
    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "style_frame": self.style_frame,
            "form": self.form,
            "instrumentation": list(self.instrumentation),
            "duration": dict(self.duration),
            "tonality": dict(self.tonality),
            "desired_motifs_traits": list(self.desired_motifs_traits),
            "constraints": list(self.constraints),
            "lockings": json.loads(json.dumps(self.lockings, ensure_ascii=False)),
            "acceptance_criteria": list(self.acceptance_criteria),
        }

    def canonical_sha256(self) -> str:
        raw = json.dumps(self.to_dict(), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class AttemptRecord:
    """Consignation d'un essai LLM : empreintes seulement, jamais le prompt.

    ``raw_output`` est la sortie brute tronquée à MAX_ATTEMPT_OUTPUT_CHARS
    (ou ``None`` si le transport a échoué sans sortie) ; ``truncated``
    signale la troncature et ``raw_output_sha256``/len couvrent la sortie
    intégrale. ``selected`` marque le premier candidat validé (choix retenu).
    """

    attempt: int
    prompt_sha256: str
    outcome: str  # "accepted" | "rejected" | "transport_failed"
    errors: tuple[str, ...] = ()
    raw_output: Optional[str] = None
    raw_output_sha256: Optional[str] = None
    raw_output_chars: int = 0
    truncated: bool = False
    selected: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "attempt": self.attempt,
            "prompt_sha256": self.prompt_sha256,
            "outcome": self.outcome,
            "errors": list(self.errors),
            "raw_output": self.raw_output,
            "raw_output_sha256": self.raw_output_sha256,
            "raw_output_chars": self.raw_output_chars,
            "truncated": self.truncated,
            "selected": self.selected,
        }


@dataclass
class RunReport:
    """Traçabilité d'un run, sans secret ni prompt en clair."""

    mode: str  # "structured" | "llm"
    llm_used: bool
    seed: Optional[int] = None
    provider: Optional[str] = None
    model: Optional[str] = None
    api_version: Optional[str] = None
    prompt_sha256: Optional[str] = None
    intent_sha256: Optional[str] = None
    llm_status: str = ""
    errors: list[str] = field(default_factory=list)
    # Historique additif des essais LLM (chantier 45) : vide hors voie LLM.
    attempts: list[AttemptRecord] = field(default_factory=list)
    max_attempts: Optional[int] = None
    temperature: Optional[float] = None
    timeout_per_attempt_seconds: Optional[float] = None
    global_budget_seconds: Optional[float] = None
    selected_attempt: Optional[int] = None

    def to_dict(self) -> dict[str, Any]:
        attempts = [a.to_dict() for a in self.attempts]
        return {
            "mode": self.mode,
            "llm_used": self.llm_used,
            "seed": self.seed,
            "provider": self.provider,
            "model": self.model,
            "api_version": self.api_version,
            "adapter_version": ADAPTER_VERSION,
            "prompt_sha256": self.prompt_sha256,
            "intent_sha256": self.intent_sha256,
            "llm_status": self.llm_status,
            "errors": list(self.errors),
            "attempts": attempts,
            "max_attempts": self.max_attempts,
            "temperature": self.temperature,
            "timeout_per_attempt_seconds": self.timeout_per_attempt_seconds,
            "global_budget_seconds": self.global_budget_seconds,
            "selected_attempt": self.selected_attempt,
        }


@dataclass(frozen=True)
class LLMConfig:
    provider: str
    model: str
    base_url: str
    api_key: str = ""
    api_version: str = ""
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    temperature: float = DEFAULT_TEMPERATURE

    def __post_init__(self) -> None:
        if not (0.0 <= float(self.temperature) <= MAX_TEMPERATURE):
            raise ValueError(
                f"température LLM hors borne [0, {MAX_TEMPERATURE:g}] : "
                f"{self.temperature!r}"
            )
        if not (0.0 < float(self.timeout_seconds) <= MAX_TIMEOUT_SECONDS):
            raise ValueError(
                f"timeout LLM hors borne (0, {MAX_TIMEOUT_SECONDS:g}] : "
                f"{self.timeout_seconds!r}"
            )

    def public_status(self) -> dict[str, Any]:
        return {
            "configured": True,
            "provider": self.provider,
            "model": self.model,
            "api_version": self.api_version or None,
            "api_key_present": bool(self.api_key),
        }


# --------------------------------------------------------------------------- #
# Validation champ par champ (noyau) — aucune coercition silencieuse
# --------------------------------------------------------------------------- #


def _is_number(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _join_vocab(values: Sequence[str]) -> str:
    return ", ".join(sorted(values))


def _text_errors(path: str, v: Any, errors: list[str], *, max_len: int = MAX_TEXT) -> Optional[str]:
    if not isinstance(v, str):
        errors.append(
            f"{path}: chaîne attendue (texte non vide, ≤ {max_len} caractères après "
            f"suppression des espaces extrêmes), reçu {type(v).__name__}"
        )
        return None
    s = v.strip()
    if not s:
        errors.append(f"{path}: texte vide interdit — chaîne non vide attendue")
        return None
    if len(s) > max_len:
        errors.append(f"{path}: texte trop long ({len(s)} > {max_len}) — chaîne de ≤ {max_len} caractères attendue")
        return None
    if _CONTROL.search(s):
        errors.append(f"{path}: caractère de contrôle interdit — chaîne sans caractère de contrôle attendue")
        return None
    return s


def _validate_duration(v: Any, errors: list[str], path: str = "duration") -> Optional[dict[str, Any]]:
    if not isinstance(v, Mapping):
        errors.append(
            f"{path}: objet attendu ({{target_seconds: nombre requis dans "
            f"(0, {MAX_DURATION_SECONDS:g}], tolerance_seconds?: nombre, bars?: entier}}) "
            f"— liste/chaîne/nombre interdits, reçu {type(v).__name__}"
        )
        return None
    for k in v:
        if k not in DURATION_FIELDS:
            errors.append(
                f"{path}.{k}: champ inconnu hors schéma — objet {{{', '.join(DURATION_FIELDS)}}} attendu"
            )
    if "target_seconds" not in v:
        errors.append(
            f"{path}.target_seconds: champ requis manquant — forme attendue "
            f"{{target_seconds: nombre dans (0, {MAX_DURATION_SECONDS:g}]}}"
        )
        return None
    out: dict[str, Any] = {}
    t = v["target_seconds"]
    if not _is_number(t) or not (0 < float(t) <= MAX_DURATION_SECONDS):
        errors.append(
            f"{path}.target_seconds: nombre dans (0, {MAX_DURATION_SECONDS:g}] attendu, "
            f"reçu {t!r} — nombre (pas chaîne/booléen/liste/objet) requis"
        )
    else:
        out["target_seconds"] = float(t)
    if "tolerance_seconds" in v:
        tol = v["tolerance_seconds"]
        if not _is_number(tol) or float(tol) < 0 or (_is_number(t) and float(tol) > float(t)):
            errors.append(
                f"{path}.tolerance_seconds: nombre >= 0 et <= target_seconds attendu, "
                f"reçu {tol!r}"
            )
        else:
            out["tolerance_seconds"] = float(tol)
    if "bars" in v:
        b = v["bars"]
        if isinstance(b, bool) or not isinstance(b, int) or not (1 <= b <= MAX_BARS):
            errors.append(f"{path}.bars: entier dans [1, {MAX_BARS}] attendu, reçu {b!r}")
        else:
            out["bars"] = b
    return out if "target_seconds" in out else None


def _validate_tonality(v: Any, errors: list[str], path: str = "tonality") -> Optional[dict[str, Any]]:
    canon_tonics = sorted(set(TONICS.values()))
    if not isinstance(v, Mapping):
        errors.append(
            f"{path}: objet attendu ({{tonic: chaîne canonique, mode: chaîne}}), "
            f"reçu {type(v).__name__}"
        )
        return None
    for k in v:
        if k not in TONALITY_FIELDS:
            errors.append(
                f"{path}.{k}: champ inconnu hors schéma — objet "
                f"{{{', '.join(TONALITY_FIELDS)}}} attendu"
            )
    out: dict[str, Any] = {}
    if "tonic" not in v:
        errors.append(
            f"{path}.tonic: champ requis manquant — forme attendue "
            f"{{tonic: chaîne parmi {{{_join_vocab(canon_tonics)}}}, mode: chaîne}}"
        )
    elif not isinstance(v["tonic"], str) or v["tonic"].strip().upper() not in TONICS:
        errors.append(
            f"{path}.tonic: tonique hors vocabulaire ({canon_tonics}) — "
            f"chaîne canonique parmi {{{_join_vocab(canon_tonics)}}} attendue, reçu {v['tonic']!r}"
        )
    else:
        out["tonic"] = TONICS[v["tonic"].strip().upper()]
    if "mode" not in v:
        errors.append(
            f"{path}.mode: champ requis manquant — forme attendue "
            f"{{tonic: chaîne, mode: chaîne parmi {{{_join_vocab(MODES)}}}}}"
        )
    elif not isinstance(v["mode"], str) or v["mode"].strip().lower() not in MODES:
        errors.append(
            f"{path}.mode: mode hors vocabulaire ({sorted(MODES)}) — "
            f"chaîne parmi {{{_join_vocab(MODES)}}} attendue, reçu {v['mode']!r}"
        )
    else:
        out["mode"] = v["mode"].strip().lower()
    return out if len(out) == 2 else None


def _validate_string_list(v: Any, errors: list[str], path: str, *, required: bool) -> Optional[list[str]]:
    if v is None and not required:
        return []
    if not isinstance(v, (list, tuple)):
        errors.append(
            f"{path}: liste de chaînes attendue (JSON array), reçu {type(v).__name__} "
            f"— jamais une chaîne unique"
        )
        return None
    if required and len(v) == 0:
        errors.append(f"{path}: liste vide interdite — liste non vide de chaînes attendue")
        return None
    out: list[str] = []
    for i, item in enumerate(v):
        s = _text_errors(f"{path}[{i}]", item, errors)
        if s is not None:
            out.append(s)
    return out


def validate_intent(data: Any) -> Intent:
    """Valide un candidat entier et le canonise. Lève IntentRejected (motifs)."""
    errors: list[str] = []
    if not isinstance(data, Mapping):
        raise IntentRejected(
            [f"racine: objet JSON attendu ({{champs Intent}}), reçu {type(data).__name__}"]
        )
    for k in data:
        if k not in INTENT_FIELDS:
            errors.append(
                f"{k}: champ inconnu hors schéma (notes brutes jamais acceptées) — "
                f"champs {{{', '.join(INTENT_FIELDS)}}} attendus"
            )
    for k in INTENT_FIELDS:
        if k not in data and k not in ("desired_motifs_traits", "constraints", "lockings"):
            errors.append(f"{k}: champ requis manquant")

    if "schema_version" in data and data["schema_version"] != SCHEMA_VERSION:
        errors.append(f"schema_version: {SCHEMA_VERSION!r} attendu (chaîne), reçu {data['schema_version']!r}")

    style = _text_errors("style_frame", data.get("style_frame"), errors, max_len=MAX_STYLE_FRAME_CHARS) if "style_frame" in data else None

    form = None
    if "form" in data:
        if isinstance(data["form"], str) and data["form"].strip().lower() in FORMS:
            form = data["form"].strip().lower()
        else:
            errors.append(
                f"form: forme hors vocabulaire ({sorted(FORMS)}) — "
                f"chaîne parmi {{{_join_vocab(FORMS)}}} attendue, reçu {data['form']!r}"
            )

    instrumentation: list[str] = []
    if "instrumentation" in data:
        raw = data["instrumentation"]
        if not isinstance(raw, (list, tuple)) or len(raw) == 0:
            errors.append(
                f"instrumentation: liste non vide de chaînes attendue, "
                f"reçu {type(raw).__name__} — forme attendue "
                f"[\"piano\"] (liste JSON, jamais une chaîne)"
            )
        else:
            seen: list[str] = []
            for i, item in enumerate(raw):
                if not isinstance(item, str):
                    errors.append(
                        f"instrumentation[{i}]: chaîne attendue parmi "
                        f"{{{_join_vocab(INSTRUMENTS)}}}, reçu {type(item).__name__}"
                    )
                    continue
                code = item.strip().lower().replace(" ", "_").replace("-", "_")
                if code not in INSTRUMENTS:
                    errors.append(
                        f"instrumentation[{i}]: instrument hors vocabulaire — "
                        f"chaîne parmi {{{_join_vocab(INSTRUMENTS)}}} attendue, "
                        f"reçu {item!r} (code normalisé {code!r})"
                    )
                elif code not in seen:
                    seen.append(code)
            instrumentation = sorted(seen)

    duration = _validate_duration(data["duration"], errors) if "duration" in data else None
    tonality = _validate_tonality(data["tonality"], errors) if "tonality" in data else None

    traits: list[str] = []
    if "desired_motifs_traits" in data:
        raw_traits = _validate_string_list(data["desired_motifs_traits"], errors, "desired_motifs_traits", required=False)
        for t in raw_traits or []:
            if t in TRAITS or (t.startswith("motif:") and 1 <= len(t) - 6 <= MAX_MOTIF_CHARS):
                if t not in traits:
                    traits.append(t)
            else:
                errors.append(
                    f"desired_motifs_traits: trait/motif hors vocabulaire: {t!r} — "
                    f"code parmi {{{_join_vocab(TRAITS)}}} ou "
                    f"'motif:<description 1..{MAX_MOTIF_CHARS} caractères>' attendu"
                )
        traits.sort()

    constraints = _validate_string_list(data.get("constraints", []), errors, "constraints", required=False) or []
    criteria = _validate_string_list(data.get("acceptance_criteria"), errors, "acceptance_criteria", required=True) or []

    lockings: dict[str, Any] = {}
    if "lockings" in data:
        raw_lock = data["lockings"]
        if not isinstance(raw_lock, Mapping):
            errors.append(
                f"lockings: objet champ->valeur attendu (clés de premier niveau "
                f"verrouillables uniquement {{{_join_vocab(LOCKABLE_FIELDS)}}}, "
                f"jamais de clé pointée), reçu {type(raw_lock).__name__}"
            )
        else:
            for k, val in raw_lock.items():
                if k not in LOCKABLE_FIELDS:
                    hint = ""
                    if isinstance(k, str) and "." in k:
                        base_field = k.split(".", 1)[0]
                        hint = (
                            f" — clé pointée interdite : verrouiller le champ de premier "
                            f"niveau {base_field!r} entier avec sa valeur complète valide "
                            f"(jamais {k!r})"
                        )
                    errors.append(
                        f"lockings.{k}: champ non verrouillable inconnu{hint} — "
                        f"clés admises (premier niveau uniquement) "
                        f"{{{_join_vocab(LOCKABLE_FIELDS)}}}, valeurs complètes valides du champ"
                    )
                else:
                    lockings[k] = val
            # La valeur verrouillée doit elle-même passer la validation du champ.
            if lockings:
                probe = {
                    "schema_version": SCHEMA_VERSION, "style_frame": "sonde",
                    "form": "free", "instrumentation": ["piano"],
                    "duration": {"target_seconds": 60}, "tonality": {"tonic": "C", "mode": "major"},
                    "desired_motifs_traits": [], "constraints": [], "lockings": {},
                    "acceptance_criteria": ["sonde"],
                }
                for k, val in lockings.items():
                    probe[k] = val
                try:
                    validated_probe = validate_intent(probe)
                    source = {"duration": duration, "tonality": tonality, "form": form,
                              "instrumentation": instrumentation, "style_frame": style,
                              "desired_motifs_traits": traits, "constraints": constraints,
                              "acceptance_criteria": criteria}
                    for k in lockings:
                        v = source.get(k)  # type: ignore[arg-type]
                        if v is not None:
                            lockings[k] = v if not isinstance(v, list) else list(v)  # type: ignore[dict-item]
                except IntentRejected as locked_exc:
                    locked_detail = "; ".join(locked_exc.errors)
                    for k in lockings:
                        errors.append(
                            f"lockings.{k}: au moins une valeur verrouillée est invalide "
                            f"pour son champ — valeur complète valide du champ attendue "
                            f"(premier niveau uniquement) : {locked_detail}"
                        )

    if errors:
        raise IntentRejected(errors)
    return Intent(
        style_frame=style or "", form=form or "", instrumentation=tuple(instrumentation),
        duration=duration or {}, tonality=tonality or {},
        desired_motifs_traits=tuple(traits), constraints=tuple(constraints),
        lockings=lockings, acceptance_criteria=tuple(criteria),
    )


# --------------------------------------------------------------------------- #
# Voie structurée déterministe (sans LLM, hors ligne)
# --------------------------------------------------------------------------- #


def intent_from_structured(structured: Mapping[str, Any]) -> Intent:
    """Même schéma, même validation que la voie LLM — déterministe et hors ligne."""
    if not isinstance(structured, Mapping):
        raise IntentRejected(
            [f"structuré: objet attendu ({{champs Intent}}), reçu {type(structured).__name__}"]
        )
    return validate_intent(dict(structured))


def build_structured_intent(*, style_frame: str, form: str, instrumentation: Sequence[str],
                              duration: Mapping[str, Any], tonality: Mapping[str, Any],
                              acceptance_criteria: Sequence[str],
                              desired_motifs_traits: Sequence[str] = (),
                              constraints: Sequence[str] = (),
                              lockings: Optional[Mapping[str, Any]] = None) -> Intent:
    return intent_from_structured({
        "schema_version": SCHEMA_VERSION, "style_frame": style_frame, "form": form,
        "instrumentation": list(instrumentation), "duration": dict(duration),
        "tonality": dict(tonality), "desired_motifs_traits": list(desired_motifs_traits),
        "constraints": list(constraints), "lockings": dict(lockings or {}),
        "acceptance_criteria": list(acceptance_criteria),
    })


# --------------------------------------------------------------------------- #
# Configuration LLM par l'environnement (.env : racine du dépôt, puis cwd)
# --------------------------------------------------------------------------- #


def _parse_dotenv(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for line in lines:
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        key, _, value = s.partition("=")
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if key:
            out[key] = value
    return out


def load_llm_config(*, repo_root: Optional[Path] = None, cwd: Optional[Path] = None,
                    environ: Optional[Mapping[str, str]] = None) -> tuple[Optional[LLMConfig], dict[str, Any]]:
    """Cherche racine du dépôt puis répertoire courant ; l'environnement prime.

    Retourne (config ou None, statut public sans valeurs de secrets). Config
    absente si provider/modèle/base_url manquent ou sont vides.
    """
    env: Mapping[str, str] = os.environ if environ is None else environ
    merged: dict[str, str] = {}
    sources: list[str] = []
    candidates = []
    if repo_root is not None:
        candidates.append(Path(repo_root) / ".env")
    candidates.append(Path(cwd or Path.cwd()) / ".env")
    for cand in candidates:
        if cand.is_file() and str(cand) not in sources:
            # Premier fichier trouvé gagne par clé ; le second ne complète que les absentes.
            for k, v in _parse_dotenv(cand).items():
                merged.setdefault(k, v)
            sources.append(str(cand))
    for name in ENV_NAMES:
        if name in env:
            merged[name] = env[name]

    missing = [n for n in (ENV_PROVIDER, ENV_MODEL, ENV_BASE_URL) if not merged.get(n, "").strip()]
    timeout = DEFAULT_TIMEOUT_SECONDS
    raw_timeout = merged.get(ENV_TIMEOUT, "").strip()
    if raw_timeout:
        try:
            timeout = min(max(float(raw_timeout), 0.1), MAX_TIMEOUT_SECONDS)
        except ValueError:
            timeout = DEFAULT_TIMEOUT_SECONDS
    status: dict[str, Any] = {
        "configured": not missing,
        "env_files_found": sources,
        "missing_env_names": missing,
        "env_var_names": list(ENV_NAMES),
        "search_order": ["repo_root/.env", "cwd/.env", "process environment (prioritaire)"],
    }
    if missing:
        status["reason"] = (
            "LLM absent : configuration incomplète (manquent : " + ", ".join(missing) +
            ") ; fournir un Intent structuré déterministe."
        )
        return None, status
    cfg = LLMConfig(
        provider=merged[ENV_PROVIDER].strip(), model=merged[ENV_MODEL].strip(),
        base_url=merged[ENV_BASE_URL].strip(), api_key=merged.get(ENV_API_KEY, ""),
        api_version=merged.get(ENV_API_VERSION, "").strip(), timeout_seconds=timeout,
    )
    status.update(cfg.public_status())
    status["reason"] = "LLM configuré."
    return cfg, status


def llm_status(**kwargs: Any) -> dict[str, Any]:
    cfg, status = load_llm_config(**kwargs)
    return status


# --------------------------------------------------------------------------- #
# Adaptateur LLM optionnel (transport injectable ; HTTP stdlib par défaut)
# --------------------------------------------------------------------------- #

Transport = Callable[[str, LLMConfig], str]


def _prompt_example() -> Intent:
    """Exemple complet valide du prompt, construit par la voie structurée canonique."""
    return build_structured_intent(
        style_frame="exemple de style",
        form="binary",
        instrumentation=["piano"],
        duration={"target_seconds": 60, "tolerance_seconds": 5, "bars": 16},
        tonality={"tonic": "C", "mode": "major"},
        acceptance_criteria=["forme binaire audible"],
        desired_motifs_traits=["contrepoint"],
        constraints=["sans modulation"],
        lockings={"form": "binary", "tonality": {"tonic": "C", "mode": "major"}},
    )


def build_system_prompt() -> str:
    """Contrat de schéma explicite construit depuis les constantes du module.

    Types JSON par champ, requis/facultatif, vocabulaires canoniques et bornes
    dérivés de INTENT_FIELDS/FORMS/INSTRUMENTS/MODES/TONICS/TRAITS/
    DURATION_FIELDS/TONALITY_FIELDS/LOCKABLE_FIELDS — aucune seconde source
    de vérité. L'exemple est produit par build_structured_intent donc validé
    par validate_intent.
    """
    canon_tonics = sorted(set(TONICS.values()))
    accepted_tonic_spellings = sorted(TONICS)
    duration_fields = ", ".join(f"{name}?" if name != "target_seconds" else name
                                  for name in DURATION_FIELDS)
    lines = [
        "Tu traduis une demande de composition en JSON strict conforme au schéma "
        f"AnaMu Intent v{SCHEMA_VERSION}. Réponds uniquement avec l'objet JSON, "
        "sans notes musicales ni markdown. Aucun champ supplémentaire.",
        f"Champs de premier niveau ({', '.join(INTENT_FIELDS)}) :",
        f"- schema_version : chaîne requise, exactement {SCHEMA_VERSION!r}.",
        f"  style_frame : chaîne requise non vide (≤ {MAX_STYLE_FRAME_CHARS} caractères après strip).",
        f"  form : chaîne requise parmi {{{_join_vocab(FORMS)}}}.",
        f"  instrumentation : liste JSON requise NON VIDE de chaînes parmi "
        f"{{{_join_vocab(INSTRUMENTS)}}} ; jamais une chaîne unique (interdit : \"piano\").",
        f"  duration : objet requis {{{duration_fields}}} : "
        f"target_seconds (nombre requis, 0 < valeur ≤ {MAX_DURATION_SECONDS:g}), "
        f"tolerance_seconds? (nombre ≥ 0 et ≤ target_seconds), "
        f"bars? (entier 1..{MAX_BARS}). Aucun autre sous-champ.",
        f"  tonality : objet requis {{{', '.join(TONALITY_FIELDS)}}} : "
        f"tonic chaîne canonique parmi {{{_join_vocab(canon_tonics)}}} "
        f"(orthographes admises {', '.join(accepted_tonic_spellings)} canonisées en dièses), "
        f"mode chaîne parmi {{{_join_vocab(MODES)}}}.",
        f"  desired_motifs_traits : liste JSON facultative de chaînes, chacune parmi "
        f"{{{_join_vocab(TRAITS)}}} ou \"motif:<description 1..{MAX_MOTIF_CHARS} caractères>\".",
        f"  constraints : liste JSON facultative de chaînes non vides (≤ {MAX_TEXT} caractères).",
        f"  lockings : objet facultatif champ->valeur verrouillée ; clés = champs de "
        f"premier niveau verrouillables uniquement {{{_join_vocab(LOCKABLE_FIELDS)}}} ; "
        f"chaque valeur = valeur COMPLÈTE et VALIDE du champ (ex. verrouiller "
        f"duration exige un objet duration complet avec target_seconds ; verrouiller "
        f"tonality exige un objet tonality complet). Jamais de clé pointée "
        f"(interdits : \"tonality.tonic\", \"duration.bars\" — ce sont des sous-champs, "
        f"pas des champs de premier niveau).",
        f"  acceptance_criteria : liste JSON requise NON VIDE de chaînes non vides.",
        "Exemple complet et valide (forme exacte à imiter) :",
        json.dumps(_prompt_example().to_dict(), ensure_ascii=False, indent=2),
    ]
    return "\n".join(lines)


_SYSTEM = build_system_prompt()


def build_prompt(user_prompt: str) -> str:
    if not isinstance(user_prompt, str) or not user_prompt.strip():
        raise IntentRejected(["prompt: texte non vide attendu"])
    if len(user_prompt) > MAX_PROMPT_CHARS:
        raise IntentRejected([f"prompt: trop long ({len(user_prompt)} > {MAX_PROMPT_CHARS})"])
    return f"{_SYSTEM}\n\nDemande :\n{user_prompt.strip()}"


def _http_transport(prompt: str, cfg: LLMConfig) -> str:
    payload = json.dumps({
        "model": cfg.model,
        "messages": [{"role": "system", "content": _SYSTEM},
                     {"role": "user", "content": prompt.split("\n\nDemande :\n", 1)[-1]}],
        "temperature": float(cfg.temperature),
    }).encode("utf-8")
    req = urllib.request.Request(cfg.base_url, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    if cfg.api_key:
        req.add_header("Authorization", f"Bearer {cfg.api_key}")
    if cfg.api_version:
        req.add_header("X-API-Version", cfg.api_version)
    try:
        with urllib.request.urlopen(req, timeout=cfg.timeout_seconds) as resp:  # noqa: S310 - URL configuré par l'opérateur
            raw = resp.read(MAX_RESPONSE_BYTES + 1)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        # Ne jamais inclure l'URL complète ni les en-têtes (secret possible).
        raise LLMUnavailable(f"appel LLM en échec ({type(exc).__name__}) ; aucun Intent produit") from None
    if len(raw) > MAX_RESPONSE_BYTES:
        raise LLMUnavailable("réponse LLM trop volumineuse ; rejetée sans exécution")
    try:
        data = json.loads(raw.decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError, UnicodeDecodeError):
        raise LLMUnavailable("réponse LLM au format inattendu ; rejetée sans exécution") from None
    if not isinstance(content, str):
        raise LLMUnavailable("contenu LLM non textuel ; rejeté sans exécution")
    return content


def _parse_llm_json(raw: str) -> Any:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    try:
        return json.loads(text)
    except ValueError:
        raise IntentRejected(["LLM: sortie non JSON — rejetée, jamais exécutée comme notes"]) from None


def intent_from_prompt(user_prompt: str, *, seed: int = 0,
                       transport: Optional[Transport] = None,
                       repo_root: Optional[Path] = None, cwd: Optional[Path] = None,
                       environ: Optional[Mapping[str, str]] = None,
                       max_attempts: int = MAX_ATTEMPTS) -> tuple[Intent, RunReport]:
    """Voie LLM : prompt -> candidat JSON -> validation noyau, réessais bornés.

    Au plus ``max_attempts`` essais séquentiels (défaut MAX_ATTEMPTS=3 = 1
    initial + 2 réessais) ; entre essais, les motifs ``IntentRejected.errors``
    du candidat précédent sont joints au prompt de correction. Le choix
    retenu est le premier candidat validé ; une sortie hors schéma n'est
    jamais exécutée ni promue — à épuisement, ``IntentRejected`` explicite
    porte l'historique complet (``report.attempts``). Température bornée
    (cfg, défaut 0, ≤ 1), timeout par essai ``cfg.timeout_seconds``, budget
    global publié = max_attempts × timeout.
    """
    cfg, status = load_llm_config(repo_root=repo_root, cwd=cwd, environ=environ)
    if cfg is None:
        raise LLMUnavailable(
            "LLM absent : aucun adaptateur configuré. " + status["reason"] +
            " Fournir un Intent structuré via intent_from_structured().",
            status=status,
        )
    if not isinstance(max_attempts, int) or isinstance(max_attempts, bool) \
            or not (1 <= max_attempts <= MAX_ATTEMPTS):
        raise IntentRejected(
            [f"max_attempts: entier dans [1, {MAX_ATTEMPTS}] attendu, reçu {max_attempts!r}"]
        )
    base_prompt = build_prompt(user_prompt)
    digest = hashlib.sha256(base_prompt.encode("utf-8")).hexdigest()
    report = RunReport(mode="llm", llm_used=True, seed=None, provider=cfg.provider,
                       model=cfg.model, api_version=cfg.api_version or None,
                       prompt_sha256=digest, llm_status="configured",
                       max_attempts=max_attempts,
                       temperature=float(cfg.temperature),
                       timeout_per_attempt_seconds=float(cfg.timeout_seconds),
                       global_budget_seconds=float(max_attempts) * float(cfg.timeout_seconds),
                       selected_attempt=None)
    call = transport or _http_transport
    last_errors: list[str] = []
    for attempt in range(1, max_attempts + 1):
        if attempt == 1:
            prompt = base_prompt
        else:
            motifs = "\n".join(f"- {e}" for e in last_errors)
            prompt = (
                base_prompt
                + "\n\nCorrection requise : ta sortie précédente a été rejetée "
                "pour ces motifs (schéma Intent) :\n" + motifs
                + "\nRéponds uniquement avec l'objet JSON Intent corrigé, "
                "sans notes ni markdown."
            )
        prompt_digest = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        try:
            raw = call(prompt, cfg)
        except Exception as exc:  # transport (dont LLMUnavailable HTTP) : échec nommé, jamais promu
            report.attempts.append(AttemptRecord(
                attempt=attempt, prompt_sha256=prompt_digest,
                outcome="transport_failed", errors=(str(exc),)))
            report.errors = [f"essai {attempt}: transport_failed — {exc}"]
            raise IntentRejected(report.errors, report=report) from None
        if not isinstance(raw, str):
            report.attempts.append(AttemptRecord(
                attempt=attempt, prompt_sha256=prompt_digest,
                outcome="rejected", errors=("LLM: sortie non textuelle",),
                raw_output=None))
            report.errors = [f"essai {attempt}: LLM: sortie non textuelle"]
            raise IntentRejected(report.errors, report=report)
        raw_sha = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        raw_bounded = raw[:MAX_ATTEMPT_OUTPUT_CHARS]
        truncated = len(raw) > MAX_ATTEMPT_OUTPUT_CHARS
        try:
            candidate = _parse_llm_json(raw)
            intent = validate_intent(candidate)
        except IntentRejected as exc:
            last_errors = list(exc.errors)
            report.attempts.append(AttemptRecord(
                attempt=attempt, prompt_sha256=prompt_digest,
                outcome="rejected", errors=tuple(last_errors),
                raw_output=raw_bounded, raw_output_sha256=raw_sha,
                raw_output_chars=len(raw), truncated=truncated,
                selected=False))
            continue
        report.attempts.append(AttemptRecord(
            attempt=attempt, prompt_sha256=prompt_digest,
            outcome="accepted", errors=(),
            raw_output=raw_bounded, raw_output_sha256=raw_sha,
            raw_output_chars=len(raw), truncated=truncated,
            selected=True))
        report.selected_attempt = attempt
        report.intent_sha256 = intent.canonical_sha256()
        report.errors = []
        return intent, report
    # Épuisement : échec explicite avec motifs par essai, rien n'est promu.
    report.errors = [
        f"essai {a.attempt}: " + "; ".join(a.errors) for a in report.attempts
    ]
    raise IntentRejected(
        [f"épuisement des {max_attempts} essais LLM sans candidat valide"] + report.errors,
        report=report,
    )


def resolve_intent(*, structured: Optional[Mapping[str, Any]] = None,
                   prompt: Optional[str] = None, seed: int = 0,
                   transport: Optional[Transport] = None,
                   repo_root: Optional[Path] = None, cwd: Optional[Path] = None,
                   environ: Optional[Mapping[str, str]] = None) -> tuple[Intent, RunReport]:
    """Point d'entrée unique : structuré déterministe, sinon LLM si configuré.

    Sans structuré ni LLM configuré, lève LLMUnavailable explicite — jamais
    d'échec silencieux ni de repli inventé.
    """
    if structured is not None:
        _, status = load_llm_config(repo_root=repo_root, cwd=cwd, environ=environ)
        try:
            intent = intent_from_structured(structured)
        except IntentRejected as exc:
            report = RunReport(mode="structured", llm_used=False, seed=int(seed),
                               llm_status=status.get("reason", ""), errors=list(exc.errors))
            raise IntentRejected(exc.errors, report=report) from None
        report = RunReport(mode="structured", llm_used=False, seed=int(seed),
                           intent_sha256=intent.canonical_sha256(),
                           llm_status=status.get("reason", ""))
        return intent, report
    if prompt is not None:
        return intent_from_prompt(prompt, seed=seed, transport=transport,
                                  repo_root=repo_root, cwd=cwd, environ=environ)
    _, status = load_llm_config(repo_root=repo_root, cwd=cwd, environ=environ)
    raise LLMUnavailable(
        "Aucun Intent structuré fourni et " + status.get("reason", "LLM absent") +
        " Fournir structured=... ou configurer le LLM.",
        status=status,
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    import argparse

    p = argparse.ArgumentParser(prog="anamu-composition-intent", description="Contrat d'intention de composition (LLM optionnel).")
    sub = p.add_subparsers(dest="cmd", required=True)
    s_status = sub.add_parser("status", help="Signaler la présence/absence du LLM (sans valeurs).")
    s_status.add_argument("--repo-root", type=Path, default=Path.cwd())
    s_struct = sub.add_parser("structured", help="Valider un Intent structuré JSON (hors ligne).")
    s_struct.add_argument("intent_json", type=Path)
    s_struct.add_argument("--seed", type=int, default=0)
    s_struct.add_argument("--repo-root", type=Path, default=Path.cwd())
    s_prompt = sub.add_parser("prompt", help="Traduire un prompt via le LLM configuré (sinon erreur explicite).")
    s_prompt.add_argument("--text", required=True)
    s_prompt.add_argument("--repo-root", type=Path, default=Path.cwd())
    args = p.parse_args(argv)

    if args.cmd == "status":
        print(json.dumps(llm_status(repo_root=args.repo_root), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "structured":
        data = json.loads(args.intent_json.read_text(encoding="utf-8"))
        intent, report = resolve_intent(structured=data, seed=args.seed, repo_root=args.repo_root)
        print(json.dumps({"intent": intent.to_dict(), "report": report.to_dict()}, ensure_ascii=False, indent=2))
        return 0
    intent, report = intent_from_prompt(args.text, repo_root=args.repo_root)
    print(json.dumps({"intent": intent.to_dict(), "report": report.to_dict()}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

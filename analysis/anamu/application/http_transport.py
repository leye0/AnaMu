"""Transport HTTP local minimal de la facade validee (chantier 8).

Ce module expose `anamu.application.facade.AnaMuClient` en HTTP/JSON,
sans ajouter de regle musicale, d'interface utilisateur ni de LLM : il
traduit uniquement les requetes en appels a la facade et ses resultats
(`Project`/`Revision`/`RunRecord` via `to_dict()`) en reponses JSON.
Les operations reelles, leurs schemas, leurs limites et leurs erreurs
musicales restent ceux du port unique (`anamu.integration.ports`) ;
un echec musical d'entree reste un `RunRecord` bloque en HTTP 200
(`result.status='blocked'`), jamais promu en erreur 500.

Perimetre borne (pas une API complete d'AnaMu) :

- decouverte : `GET /operations`, `GET /operations/{operation_id}` ;
- projets : `POST /projects`, `GET /projects/{project_id}`,
  `GET /projects/{project_id}/head` ;
- execution : `POST /operations/{operation_id}/run` et le raccourci
  `POST /harmonic-intent/evaluate` (operation reelle
  `harmony.evaluate_harmonic_intent`) ;
- adoption : `POST /runs/{run_id}/proposals/{proposal_id}/adopt`.

Parcours documente (client externe, sans dependance autre que la
bibliotheque standard cote serveur) :

    # 1. decouverte
    curl http://127.0.0.1:8765/operations
    curl http://127.0.0.1:8765/operations/harmony.evaluate_harmonic_intent

    # 2. projet (document canonique MusicalDocument.to_dict())
    curl -X POST http://127.0.0.1:8765/projects \
      -H 'Content-Type: application/json' \
      -d '{"name":"demo","document":{"schema_version":1,"payload":     {"document_id":"demo","end_tick":3840,"ticks_per_quarter":480,"events":[]}}}'

    # 3. execution generique (les params sont ceux du schema de l'operation)
    curl -X POST http://127.0.0.1:8765/operations/harmony.evaluate_harmonic_intent/run \
      -H 'Content-Type: application/json' -H 'Idempotency-Key: demo-run-1' \
      -d '{"project_id":"<project_id>","params":{...},"budget":{"max_results":8}}'

    # 4. raccourci intention harmonique (project_id OU document, exclusifs)
    curl -X POST http://127.0.0.1:8765/harmonic-intent/evaluate \
      -H 'Content-Type: application/json' \
      -d '{"project_id":"<project_id>","spec":{...},"observations":{...},"profile":"gm1"}'

    # 5. adoption atomique d'une proposition produite par un run
    curl -X POST http://127.0.0.1:8765/runs/<run_id>/proposals/<proposal_id>/adopt \
      -H 'Content-Type: application/json' \
      -d '{"expected_revision_id":"<revision attendue>"}'

Contrat des erreurs et des limites (toutes explicites) :

- enveloppe unique `{"error": {"code", "message", "details",
  "recoverable"}}` reprise de `anamu.application.errors` : 400
  (`validation_failed` : JSON malforme, cle inconnue, type inattendu,
  `Transfer-Encoding` chunked ou `Content-Length` absent/invalide),
  404 (`not_found`/`operation_not_found` : route, projet, revision ou
  operation hors production, placeholders exclus), 405
  (`method_not_allowed`), 409 (`revision_conflict`, `lock_violation`,
  `idempotency_conflict` : jamais d'adoption silencieuse sur une autre
  base), 413 (`payload_too_large`), 415 (`unsupported_media_type` :
  corps POST autre que `application/json`), 422 (`contract_invalid`,
  `budget_exceeded`), 500 (`internal_error` generique, sans fuite de
  traceback) ;
- limite de requete : `max_request_bytes` (defaut
  `DEFAULT_MAX_REQUEST_BYTES`, configurable au lancement) ; au-dela,
  413 sans lire le corps. Les documents restent en outre bornes par
  `MusicalDocument` (4 000 000 octets, profondeur 32) ;
- POST exige `Content-Type: application/json`, un `Content-Length`
  explicite et un objet JSON en tete ; les cles de tete inconnues sont
  refusees (400) plutot qu'ignorees, sauf le contenu libre documente
  (`params`, `spec`, `observations`, `document.payload`, `meta`) dont
  la semantique appartient a l'operation appelee ;
- idempotence : en-tete `Idempotency-Key` et/ou champ
  `idempotency_key` du corps ; s'ils different, 400 explicite ;
- aucun secret, aucune authentification : le serveur ecoute par defaut
  sur `127.0.0.1` uniquement et se serialise sur un verrou de client
  (un processus, un `AnaMuClient`) ; lier une autre interface est un
  choix explicite de l'operateur (`--host`).

Lancement : `anamu-http [--host 127.0.0.1] [--port 8765]
[--store chemin.sqlite] [--max-request-bytes N]`, ou en Python
`create_http_server(client=...)` puis `serve_forever()`.
"""

from __future__ import annotations

import argparse
import json
import threading
from collections.abc import Mapping
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import unquote, urlparse

from anamu.application.errors import (
    AnaMuError,
    NotFound,
    PayloadTooLarge,
    ValidationFailed,
    error_envelope,
)
from anamu.application.facade import AnaMuClient
from anamu.application.model import Budget, MusicalDocument
from anamu.application.store import open_store

#: limite par defaut d'un corps de requete POST (octets), configurable
DEFAULT_MAX_REQUEST_BYTES = 16_777_216

_ROUTES: tuple[dict[str, Any], ...] = (
    {"method": "GET", "path": "/", "description": "information du service et limites du transport"},
    {"method": "GET", "path": "/operations", "description": "catalogue de production de la facade (placeholders exclus)"},
    {"method": "GET", "path": "/operations/{operation_id}", "description": "schema explicite d'une operation de production"},
    {"method": "POST", "path": "/projects", "description": "creer un projet (et sa revision initiale) ; 201"},
    {"method": "GET", "path": "/projects/{project_id}", "description": "etat agrege d'un projet"},
    {"method": "GET", "path": "/projects/{project_id}/head", "description": "revision courante d'un projet"},
    {"method": "POST", "path": "/operations/{operation_id}/run", "description": "executer une operation de production sur un projet"},
    {"method": "POST", "path": "/harmonic-intent/evaluate", "description": "raccourci facade pour harmony.evaluate_harmonic_intent"},
    {"method": "POST", "path": "/runs/{run_id}/proposals/{proposal_id}/adopt", "description": "adopter atomiquement une proposition (revision/verrous)"},
)


def _method_not_allowed(method: str, allowed: list[str], path: str) -> AnaMuError:
    return AnaMuError(
        f"methode {method} non autorisee pour {path}",
        code="method_not_allowed",
        http_status=405,
        details={"method": method, "path": path, "allowed": allowed},
    )


def _reject_unknown_keys(body: Mapping[str, Any], allowed: set[str], context: str) -> None:
    unknown = sorted(set(body) - allowed)
    if unknown:
        raise ValidationFailed(
            f"cles inconnues dans {context}: {', '.join(unknown)}",
            details={"context": context, "unknown_keys": unknown, "allowed_keys": sorted(allowed)},
        )


def _optional_string(body: Mapping[str, Any], key: str, context: str) -> str | None:
    value = body.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValidationFailed(
            f"{context}.{key}: chaine requise",
            details={"field": f"{context}.{key}", "type": type(value).__name__},
        )
    return value


def _optional_int(body: Mapping[str, Any], key: str, context: str) -> int | None:
    value = body.get(key)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationFailed(
            f"{context}.{key}: entier requis",
            details={"field": f"{context}.{key}", "type": type(value).__name__},
        )
    return value


def _optional_mapping(body: Mapping[str, Any], key: str, context: str) -> Mapping[str, Any] | None:
    value = body.get(key)
    if value is None:
        return None
    if not isinstance(value, Mapping):
        raise ValidationFailed(
            f"{context}.{key}: objet JSON requis",
            details={"field": f"{context}.{key}", "type": type(value).__name__},
        )
    return value


def _budget(body: Mapping[str, Any], context: str) -> Budget | None:
    raw = _optional_mapping(body, "budget", context)
    if raw is None:
        return None
    _reject_unknown_keys(
        raw, {"max_expansions", "max_results", "max_duration_ms"}, f"{context}.budget"
    )
    values: dict[str, int] = {}
    for key in ("max_expansions", "max_results", "max_duration_ms"):
        parsed = _optional_int(raw, key, f"{context}.budget")
        if parsed is not None:
            if parsed < 0:
                raise ValidationFailed(
                    f"{context}.budget.{key}: entier positif ou nul requis",
                    details={"field": f"{context}.budget.{key}", "value": parsed},
                )
            values[key] = parsed
    return Budget(**values)  # type: ignore[arg-type]


def _document(body: Mapping[str, Any], context: str) -> MusicalDocument | None:
    raw = _optional_mapping(body, "document", context)
    if raw is None:
        return None
    try:
        return MusicalDocument.from_dict(raw)
    except (ValueError, TypeError, KeyError) as exc:
        raise ValidationFailed(
            f"{context}.document invalide: {exc}",
            details={"field": f"{context}.document"},
        ) from None


def _idempotency_key(body: Mapping[str, Any], headers: Any, context: str) -> str:
    from_body = _optional_string(body, "idempotency_key", context) or ""
    from_header = headers.get("Idempotency-Key", "") if headers is not None else ""
    if from_header and not isinstance(from_header, str):
        raise ValidationFailed("en-tete Idempotency-Key: chaine requise")
    if from_body and from_header and from_body != from_header:
        raise ValidationFailed(
            "Idempotency-Key (en-tete) et idempotency_key (corps) different",
            details={"context": context},
        )
    return from_body or from_header or ""


def _reject_constant(value: str) -> Any:
    raise ValueError(f"constante JSON non finie refusee: {value}")


class AnaMuHTTPServer(ThreadingHTTPServer):
    """Serveur HTTP local borne autour d'un unique `AnaMuClient`."""

    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        server_address: tuple[str, int],
        client: AnaMuClient,
        *,
        max_request_bytes: int = DEFAULT_MAX_REQUEST_BYTES,
    ) -> None:
        if max_request_bytes <= 0:
            raise ValueError("max_request_bytes doit etre > 0")
        self.client = client
        self.max_request_bytes = max_request_bytes
        self.client_lock = threading.Lock()
        super().__init__(server_address, _AnaMuRequestHandler)


def create_http_server(
    host: str = "127.0.0.1",
    port: int = 0,
    *,
    client: AnaMuClient | None = None,
    store: Any = None,
    registry: Any = None,
    principal: str = "http-client",
    max_request_bytes: int = DEFAULT_MAX_REQUEST_BYTES,
) -> AnaMuHTTPServer:
    """Cree (sans servir) le transport HTTP sur un client fourni ou defaut."""
    if client is None:
        client = AnaMuClient(store=store, registry=registry, principal=principal)
    return AnaMuHTTPServer((host, port), client, max_request_bytes=max_request_bytes)


class _AnaMuRequestHandler(BaseHTTPRequestHandler):
    server_version = "AnaMuHTTP/1"
    protocol_version = "HTTP/1.1"
    timeout = 30

    # -- plumbing ----------------------------------------------------- #

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - signature stdlib
        pass

    def do_GET(self) -> None:
        self._dispatch()

    def do_POST(self) -> None:
        self._dispatch()

    def do_PUT(self) -> None:
        self._dispatch()

    def do_PATCH(self) -> None:
        self._dispatch()

    def do_DELETE(self) -> None:
        self._dispatch()

    def do_OPTIONS(self) -> None:
        self._dispatch()

    def do_HEAD(self) -> None:
        self._dispatch()

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(
            payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")
        ).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            if self.close_connection:
                self.send_header("Connection", "close")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True

    def _send_error(self, err: AnaMuError) -> None:
        self._send_json(int(err.http_status), error_envelope(err))

    def _read_json_body(self, context: str) -> dict[str, Any]:
        server: AnaMuHTTPServer = self.server  # type: ignore[assignment]
        if self.headers.get("Transfer-Encoding"):
            raise ValidationFailed(
                "Transfer-Encoding refuse : fournir un corps borne par Content-Length",
                details={"context": context, "transfer_encoding": self.headers.get("Transfer-Encoding")},
            )
        content_type = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if content_type != "application/json":
            raise AnaMuError(
                "Content-Type application/json requis pour un POST",
                code="unsupported_media_type",
                http_status=415,
                details={"context": context, "content_type": content_type or None},
            )
        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            raise ValidationFailed(
                "Content-Length requis pour un POST",
                details={"context": context},
            )
        try:
            length = int(raw_length)
        except ValueError:
            raise ValidationFailed(
                f"Content-Length invalide: {raw_length!r}",
                details={"context": context, "content_length": raw_length},
            ) from None
        if length < 0:
            raise ValidationFailed(
                f"Content-Length invalide: {length}",
                details={"context": context, "content_length": length},
            )
        if length > server.max_request_bytes:
            self.close_connection = True
            raise PayloadTooLarge(
                f"requete trop volumineuse: {length} octets > {server.max_request_bytes}",
                details={
                    "context": context,
                    "content_length": length,
                    "max_request_bytes": server.max_request_bytes,
                },
            )
        raw = self.rfile.read(length) if length else b""
        if len(raw) != length:
            raise ValidationFailed(
                "corps tronque par rapport a Content-Length",
                details={"context": context, "content_length": length, "received": len(raw)},
            )
        if not raw:
            raise ValidationFailed("corps JSON vide requis", details={"context": context})
        try:
            parsed = json.loads(
                raw.decode("utf-8"), parse_constant=_reject_constant
            )
        except (UnicodeDecodeError, ValueError) as exc:
            raise ValidationFailed(
                f"JSON invalide: {exc}", details={"context": context}
            ) from None
        if not isinstance(parsed, dict):
            raise ValidationFailed(
                "objet JSON requis en tete de requete",
                details={"context": context, "type": type(parsed).__name__},
            )
        return parsed

    # -- routage ------------------------------------------------------ #

    def _dispatch(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path or "/"
        try:
            if parsed.query:
                from urllib.parse import parse_qs

                raise ValidationFailed(
                    "parametres de requete non supportes par ce transport borne",
                    details={"path": path, "query_keys": sorted(parse_qs(parsed.query))},
                )
            segments = [unquote(part) for part in path.split("/") if part]
            status, payload = self._route(segments, path)
            self._send_json(status, payload)
        except AnaMuError as err:
            self._send_error(err)
        except (TypeError, ValueError) as exc:
            # Erreur de contrat/valeur venue du modele ou de la facade
            # (document trop grand/profond, type refuse...) : 400 explicite.
            self._send_error(
                ValidationFailed(str(exc), details={"path": path})
            )
        except Exception as exc:  # noqa: BLE001 - enveloppe sans fuite
            self._send_error(
                AnaMuError(
                    "erreur interne du transport",
                    details={"path": path, "error_type": type(exc).__name__},
                )
            )

    def _route(self, segments: list[str], path: str) -> tuple[int, Any]:
        server: AnaMuHTTPServer = self.server  # type: ignore[assignment]
        method = self.command

        # Forme (segments) -> methodes autorisees, pour un 405 explicite.
        if not segments:
            allowed = ["GET"]
            if method != "GET":
                raise _method_not_allowed(method, allowed, path)
            return 200, {
                "service": "anamu-http",
                "scope": (
                    "transport local borne de la facade validee du chantier 8 ; "
                    "pas une API complete d'AnaMu, aucune regle musicale propre"
                ),
                "limits": {
                    "max_request_bytes": server.max_request_bytes,
                    "authentication": "none (liaison 127.0.0.1 par defaut)",
                    "serialization": "appels serialises sur un unique AnaMuClient",
                },
                "routes": list(_ROUTES),
            }

        if segments == ["operations"]:
            if method != "GET":
                raise _method_not_allowed(method, ["GET"], path)
            with server.client_lock:
                catalogue = server.client.describe_operations()
            catalogue["transport"] = {"max_request_bytes": server.max_request_bytes}
            return 200, catalogue

        if len(segments) == 2 and segments[0] == "operations":
            if method != "GET":
                raise _method_not_allowed(method, ["GET"], path)
            with server.client_lock:
                return 200, server.client.operation_schema(segments[1])

        if segments == ["projects"]:
            if method != "POST":
                raise _method_not_allowed(method, ["POST"], path)
            body = self._read_json_body("POST /projects")
            _reject_unknown_keys(
                body,
                {"name", "document", "engine_version", "knowledge_fingerprint", "meta"},
                "POST /projects",
            )
            name = body.get("name")
            if not isinstance(name, str) or not name:
                raise ValidationFailed(
                    "projects.name: chaine non vide requise",
                    details={"field": "projects.name"},
                )
            with server.client_lock:
                project, revision = server.client.create_project(
                    name,
                    _document(body, "POST /projects"),
                    engine_version=_optional_string(body, "engine_version", "projects") or "",
                    knowledge_fingerprint=_optional_string(body, "knowledge_fingerprint", "projects") or "",
                    meta=_optional_mapping(body, "meta", "projects"),
                )
            return 201, {"project": project.to_dict(), "revision": revision.to_dict()}

        if len(segments) == 2 and segments[0] == "projects":
            if method != "GET":
                raise _method_not_allowed(method, ["GET"], path)
            with server.client_lock:
                return 200, server.client.project_state(segments[1])

        if len(segments) == 3 and segments[0] == "projects" and segments[2] == "head":
            if method != "GET":
                raise _method_not_allowed(method, ["GET"], path)
            with server.client_lock:
                return 200, server.client.head(segments[1]).to_dict()

        if len(segments) == 3 and segments[0] == "operations" and segments[2] == "run":
            if method != "POST":
                raise _method_not_allowed(method, ["POST"], path)
            context = f"POST /operations/{segments[1]}/run"
            body = self._read_json_body(context)
            _reject_unknown_keys(
                body,
                {"project_id", "revision_id", "params", "budget", "seed", "idempotency_key"},
                context,
            )
            project_id = _optional_string(body, "project_id", context)
            if not project_id:
                raise ValidationFailed(
                    f"{context}.project_id: chaine requise",
                    details={"field": f"{context}.project_id"},
                )
            params = _optional_mapping(body, "params", context)
            with server.client_lock:
                run = server.client.run_operation(
                    segments[1],
                    project_id=project_id,
                    revision_id=_optional_string(body, "revision_id", context),
                    params=params,
                    budget=_budget(body, context),
                    seed=_optional_int(body, "seed", context),
                    idempotency_key=_idempotency_key(body, self.headers, context),
                )
            return 200, run.to_dict()

        if segments == ["harmonic-intent", "evaluate"]:
            if method != "POST":
                raise _method_not_allowed(method, ["POST"], path)
            context = "POST /harmonic-intent/evaluate"
            body = self._read_json_body(context)
            _reject_unknown_keys(
                body,
                {
                    "spec", "project_id", "document", "revision_id", "observations",
                    "profile", "end_tick", "budget", "seed", "idempotency_key", "name",
                },
                context,
            )
            spec = _optional_mapping(body, "spec", context)
            if spec is None:
                raise ValidationFailed(
                    f"{context}.spec: objet requis",
                    details={"field": f"{context}.spec"},
                )
            profile = _optional_string(body, "profile", context) or "unknown"
            name = _optional_string(body, "name", context) or "harmonic-intent"
            with server.client_lock:
                run = server.client.evaluate_harmonic_intent(
                    spec=spec,
                    project_id=_optional_string(body, "project_id", context),
                    document=_document(body, context),
                    revision_id=_optional_string(body, "revision_id", context),
                    observations=_optional_mapping(body, "observations", context),
                    profile=profile,
                    end_tick=_optional_int(body, "end_tick", context),
                    budget=_budget(body, context),
                    seed=_optional_int(body, "seed", context),
                    idempotency_key=_idempotency_key(body, self.headers, context),
                    name=name,
                )
            return 200, run.to_dict()

        if len(segments) == 5 and segments[0] == "runs" and segments[2] == "proposals" and segments[4] == "adopt":
            if method != "POST":
                raise _method_not_allowed(method, ["POST"], path)
            context = "POST /runs/{run_id}/proposals/{proposal_id}/adopt"
            body = self._read_json_body(context)
            _reject_unknown_keys(body, {"expected_revision_id"}, context)
            with server.client_lock:
                revision = server.client.adopt(
                    segments[1],
                    segments[3],
                    expected_revision_id=_optional_string(body, "expected_revision_id", context),
                )
            return 200, revision.to_dict()

        raise NotFound(
            f"route inconnue: {method} {path}",
            details={"method": method, "path": path},
        )


def _port(value: str) -> int:
    try:
        port = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"port invalide: {value!r}") from None
    if not 0 <= port <= 65535:
        raise argparse.ArgumentTypeError(f"port hors limites: {port}")
    return port


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="anamu-http",
        description="Transport HTTP local borne de la facade AnaMu (chantier 8).",
    )
    parser.add_argument("--host", default="127.0.0.1", help="interface d'ecoute (defaut: 127.0.0.1)")
    parser.add_argument("--port", type=_port, default=8765, help="port d'ecoute (defaut: 8765)")
    parser.add_argument("--store", default="", help="chemin SQLite optionnel (defaut: memoire)")
    parser.add_argument(
        "--max-request-bytes",
        type=int,
        default=DEFAULT_MAX_REQUEST_BYTES,
        help=f"limite de corps de requete en octets (defaut: {DEFAULT_MAX_REQUEST_BYTES})",
    )
    parser.add_argument("--principal", default="http-client", help="auteur attribue aux revisions/runs")
    args = parser.parse_args(argv)
    client = AnaMuClient(
        store=open_store(args.store) if args.store else None,
        principal=args.principal,
    )
    server = create_http_server(
        args.host,
        args.port,
        client=client,
        max_request_bytes=args.max_request_bytes,
    )
    host, port = server.server_address[:2]
    print(f"AnaMu HTTP sur http://{host}:{port} (limite {server.max_request_bytes} octets/requete)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        client.close()
    return 0


__all__ = [
    "DEFAULT_MAX_REQUEST_BYTES",
    "AnaMuHTTPServer",
    "create_http_server",
    "main",
]


if __name__ == "__main__":
    raise SystemExit(main())

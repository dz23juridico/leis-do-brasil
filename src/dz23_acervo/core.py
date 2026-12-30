"""Modelo SQLite, importador determinístico e consultas do acervo DZ23.

O módulo não consulta a rede. A única fonte de conteúdo do construtor é o
``manifesto.json`` e os Markdown referenciados por ele em ``acervo/``.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import unicodedata
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Iterable


SCHEMA_VERSION = "dz23.acervo.fase2.sqlite.v1"
FTS_TOKENIZER = "unicode61 remove_diacritics 2"
ARTICLE_RE = re.compile(
    r"^\s*Art\.\s*(?P<number>\d+(?:\s*\.\s*\d+)*(?:\s*[º°ªo])?(?:\s*[-‐‑‒–—]\s*[A-Za-z])*)(?=\s|\.|$)",
    re.IGNORECASE,
)
TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
REFERENCE_RE = re.compile(
    r"(?:art(?:igo)?\.?\s*)?(?P<number>\d+(?:\s*[º°o])?(?:\s*[-‐‑‒–—]\s*[A-Za-z])?)",
    re.IGNORECASE,
)
LAW_RE = re.compile(
    r"(?:lei|decreto(?:-lei)?|decreto|medida\s+provis[oó]ria|emenda\s+constitucional)"
    r"[^0-9]{0,20}(?P<number>\d[\d.]*)"
    r"(?:\s*(?:/|de)\s*(?P<year>\d{4}))?",
    re.IGNORECASE,
)


SCHEMA_SQL = f"""
PRAGMA foreign_keys = ON;
PRAGMA user_version = 2;

CREATE TABLE norma (
    id INTEGER PRIMARY KEY,
    urn TEXT NOT NULL UNIQUE,
    arquivo TEXT NOT NULL UNIQUE,
    esfera TEXT,
    ente TEXT,
    orgao TEXT,
    tipo TEXT,
    numero TEXT,
    data TEXT,
    titulo TEXT NOT NULL,
    status TEXT,
    situacao TEXT,
    selo TEXT,
    url_oficial TEXT,
    fonte TEXT,
    licenca TEXT,
    sha256 TEXT NOT NULL,
    sha256_bruto TEXT,
    artigos INTEGER NOT NULL,
    versao_acervo TEXT,
    coletado_em TEXT,
    vigencia_verificada_em TEXT,
    fonte_vigencia TEXT,
    revogacao_por TEXT,
    revogacao_efetiva_em TEXT
);

CREATE TABLE dispositivo (
    id INTEGER PRIMARY KEY,
    norma_id INTEGER NOT NULL REFERENCES norma(id) ON DELETE CASCADE,
    chave TEXT NOT NULL,
    rotulo TEXT NOT NULL,
    tipo TEXT NOT NULL,
    ordem INTEGER NOT NULL,
    texto TEXT NOT NULL,
    linha_inicio INTEGER NOT NULL,
    linha_fim INTEGER NOT NULL,
    UNIQUE(norma_id, chave)
);

CREATE TABLE versao (
    id INTEGER PRIMARY KEY,
    dispositivo_id INTEGER NOT NULL REFERENCES dispositivo(id) ON DELETE CASCADE,
    norma_id INTEGER NOT NULL REFERENCES norma(id) ON DELETE CASCADE,
    data_inicio TEXT,
    data_fim TEXT,
    texto TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    fonte TEXT,
    url_fonte TEXT,
    UNIQUE(dispositivo_id, data_inicio, data_fim)
);

CREATE TABLE evidencia (
    id INTEGER PRIMARY KEY,
    norma_id INTEGER NOT NULL REFERENCES norma(id) ON DELETE CASCADE,
    dispositivo_id INTEGER REFERENCES dispositivo(id) ON DELETE CASCADE,
    tipo TEXT NOT NULL,
    fonte TEXT NOT NULL,
    referencia TEXT,
    valor TEXT NOT NULL,
    hash TEXT,
    coletado_em TEXT
);

CREATE TABLE relacao (
    id INTEGER PRIMARY KEY,
    origem_norma_id INTEGER NOT NULL REFERENCES norma(id) ON DELETE CASCADE,
    destino_norma_id INTEGER REFERENCES norma(id) ON DELETE SET NULL,
    origem_dispositivo_id INTEGER REFERENCES dispositivo(id) ON DELETE SET NULL,
    destino_dispositivo_id INTEGER REFERENCES dispositivo(id) ON DELETE SET NULL,
    tipo TEXT NOT NULL,
    descricao TEXT,
    fonte TEXT,
    evidencia_id INTEGER REFERENCES evidencia(id) ON DELETE SET NULL
);

CREATE TABLE precedente (
    id INTEGER PRIMARY KEY,
    norma_id INTEGER REFERENCES norma(id) ON DELETE SET NULL,
    dispositivo_id INTEGER REFERENCES dispositivo(id) ON DELETE SET NULL,
    tribunal TEXT,
    identificador TEXT,
    data TEXT,
    tese TEXT,
    texto TEXT,
    fonte TEXT,
    url_fonte TEXT,
    evidencia_id INTEGER REFERENCES evidencia(id) ON DELETE SET NULL
);

CREATE TABLE meta (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);

CREATE VIRTUAL TABLE dispositivo_fts USING fts5(
    urn,
    numero,
    titulo,
    rotulo,
    texto,
    tokenize='{FTS_TOKENIZER}'
);

CREATE INDEX idx_dispositivo_norma_ordem ON dispositivo(norma_id, ordem);
CREATE INDEX idx_versao_dispositivo_data ON versao(dispositivo_id, data_inicio);
CREATE INDEX idx_evidencia_norma_tipo ON evidencia(norma_id, tipo);
CREATE INDEX idx_relacao_origem ON relacao(origem_norma_id, tipo);
"""


@dataclass(frozen=True)
class BuildResult:
    """Resumo verificável de uma geração do banco."""

    output: Path
    normas: int
    dispositivos: int
    versoes: int
    evidencias: int
    database_sha256: str
    manifest_sha256: str


def _parse_scalar(value: str) -> Any:
    value = value.strip()
    if value in {"null", "~"}:
        return None
    if value.startswith('"') and value.endswith('"'):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value[1:-1]
    return value


def _frontmatter(raw: str) -> tuple[dict[str, Any], str]:
    normalized = raw.replace("\r\n", "\n").replace("\r", "\n")
    if not normalized.startswith("---\n"):
        raise ValueError("frontmatter ausente")
    end = normalized.find("\n---\n", 4)
    if end < 0:
        raise ValueError("frontmatter sem fechamento")
    values: dict[str, Any] = {}
    for line in normalized[4:end].splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        values[key.strip()] = _parse_scalar(value)
    # O corpus existente usa uma linha em branco após o delimitador. O
    # deslocamento preserva a mesma convenção usada pelos verificadores da Fase 1.
    return values, normalized[end + 6 :]


def _canonical_article_number(value: str) -> str:
    compact = re.sub(r"\s+", "", str(value)).strip(".")
    compact = compact.replace("º", "").replace("°", "").replace("ª", "").replace("o", "")
    compact = re.sub(r"[-‐‑‒–—]", "-", compact)
    return compact.upper()


def _article_parts(body: str) -> tuple[str, list[dict[str, Any]]]:
    lines = body.splitlines()
    starts: list[tuple[int, str, str]] = []
    for index, line in enumerate(lines):
        match = ARTICLE_RE.match(line)
        if match is None:
            continue
        number = _canonical_article_number(match.group("number"))
        starts.append((index, number, f"Art. {number}"))

    if not starts:
        raise ValueError("documento sem dispositivos Art.")

    title = "\n".join(lines[: starts[0][0]]).strip()
    totals: dict[str, int] = {}
    for _start, number, _label in starts:
        totals[number] = totals.get(number, 0) + 1
    occurrences: dict[str, int] = {}
    articles: list[dict[str, Any]] = []
    for order, (start, number, label) in enumerate(starts, 1):
        end = starts[order][0] if order < len(starts) else len(lines)
        text = "\n".join(lines[start:end]).strip()
        occurrences[number] = occurrences.get(number, 0) + 1
        key = number if totals[number] == 1 or occurrences[number] == 1 else f"{number}/occ-{occurrences[number]}"
        articles.append(
            {
                "chave": key,
                "rotulo": label,
                "ordem": order,
                "texto": text,
                "linha_inicio": start + 1,
                "linha_fim": end,
            }
        )
    return title, articles


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _json_value(value: Any) -> str:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return "" if value is None else str(value)


def _as_int(value: Any, default: int = 0) -> int:
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return default


def _valid_date(value: Any) -> str | None:
    if not value:
        return None
    candidate = str(value)
    try:
        date.fromisoformat(candidate[:10])
    except ValueError:
        return None
    return candidate[:10]


def _manifest_and_documents(root: Path, manifest_path: Path) -> tuple[dict[str, Any], list[dict[str, Any]], str]:
    raw_manifest = manifest_path.read_bytes()
    manifest = json.loads(raw_manifest.decode("utf-8"))
    records = manifest.get("registros")
    if not isinstance(records, list) or not records:
        raise ValueError("manifesto sem registros")
    documents: list[dict[str, Any]] = []
    for item in records:
        relative = Path(str(item["arquivo"]))
        if relative.parts[0] != "acervo" or relative.name != relative.parts[-1]:
            raise ValueError(f"arquivo fora de acervo: {relative}")
        path = root / relative
        if not path.is_file():
            raise FileNotFoundError(path)
        raw = path.read_text(encoding="utf-8-sig")
        metadata, body = _frontmatter(raw)
        title, articles = _article_parts(body)
        expected_articles = _as_int(item.get("artigos"))
        if len(articles) != expected_articles:
            raise ValueError(
                f"contagem de dispositivos divergente em {relative.name}: "
                f"{len(articles)} != {expected_articles}"
            )
        content_hash = _sha256_text(body.rstrip("\n"))
        if item.get("sha256") and content_hash != item["sha256"]:
            raise ValueError(f"sha256 do texto divergente em {relative.name}")
        documents.append(
            {
                "item": item,
                "metadata": metadata,
                "body": body,
                "title": title,
                "articles": articles,
                "path": path,
                "relative": relative.as_posix(),
                "content_hash": content_hash,
            }
        )
    return manifest, documents, hashlib.sha256(raw_manifest).hexdigest()


def build_database(
    root: str | Path,
    output: str | Path,
    manifest_path: str | Path | None = None,
) -> BuildResult:
    """Constrói um SQLite novo, validando o manifesto antes de inserir dados."""

    root_path = Path(root).resolve()
    output_path = Path(output).resolve()
    manifest_file = Path(manifest_path).resolve() if manifest_path else root_path / "manifesto.json"
    manifest, documents, manifest_hash = _manifest_and_documents(root_path, manifest_file)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists():
        if output_path.is_dir():
            raise IsADirectoryError(output_path)
        output_path.unlink()

    connection = sqlite3.connect(output_path)
    connection.row_factory = sqlite3.Row
    try:
        connection.executescript(SCHEMA_SQL)
        connection.execute("PRAGMA application_id = 0x445A3233")
        connection.execute("PRAGMA page_size = 4096")

        meta_rows = [
            ("schema", SCHEMA_VERSION),
            ("manifesto_schema", _json_value(manifest.get("schema"))),
            ("versao", _json_value(manifest.get("versao"))),
            ("normas_esperadas", str(_as_int(manifest.get("normas")))),
            ("artigos_esperados", str(_as_int(manifest.get("artigos")))),
            ("manifesto_sha256", manifest_hash),
            ("fts_tokenizer", FTS_TOKENIZER),
            ("gerado_de", "acervo/ e manifesto.json"),
        ]
        connection.executemany("INSERT INTO meta(chave, valor) VALUES (?, ?)", meta_rows)

        norma_ids: dict[str, int] = {}
        for document in documents:
            item = document["item"]
            metadata = document["metadata"]
            urn = str(item["urn"])
            status = metadata.get("status") or item.get("situacao")
            situacao = metadata.get("situacao") or item.get("situacao")
            values = (
                urn,
                document["relative"],
                metadata.get("esfera"),
                metadata.get("ente"),
                metadata.get("orgao"),
                metadata.get("tipo"),
                metadata.get("numero"),
                metadata.get("data"),
                document["title"],
                status,
                situacao,
                metadata.get("selo") or item.get("selo"),
                item.get("url_oficial") or metadata.get("url_oficial"),
                item.get("fonte") or metadata.get("fonte"),
                item.get("licenca") or metadata.get("licenca"),
                document["content_hash"],
                item.get("sha256_bruto") or metadata.get("sha256_bruto"),
                _as_int(item.get("artigos")),
                metadata.get("versao_acervo") or manifest.get("versao"),
                item.get("coletado_em") or metadata.get("coletado_em"),
                item.get("vigencia_verificada_em") or metadata.get("vigencia_verificada_em"),
                item.get("fonte_vigencia") or metadata.get("fonte_vigencia"),
                metadata.get("revogacao_por") or item.get("revogacao_por"),
                metadata.get("revogacao_efetiva_em") or item.get("revogacao_efetiva_em"),
            )
            cursor = connection.execute(
                """INSERT INTO norma(
                    urn, arquivo, esfera, ente, orgao, tipo, numero, data, titulo,
                    status, situacao, selo, url_oficial, fonte, licenca, sha256,
                    sha256_bruto, artigos, versao_acervo, coletado_em,
                    vigencia_verificada_em, fonte_vigencia, revogacao_por,
                    revogacao_efetiva_em
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                values,
            )
            norma_id = int(cursor.lastrowid)
            norma_ids[urn] = norma_id

            evidence_values = [
                ("manifesto", "manifesto.json", "urn", urn),
                ("texto", str(item.get("fonte") or metadata.get("fonte") or "acervo"), "arquivo", document["relative"]),
                ("hash_texto", "manifesto.json", "sha256", document["content_hash"]),
                ("vigencia", str(item.get("fonte_vigencia") or metadata.get("fonte_vigencia") or ""), "situacao", str(situacao or "")),
            ]
            evidence_ids: dict[str, int] = {}
            for evidence_type, source, reference, value in evidence_values:
                evidence_cursor = connection.execute(
                    """INSERT INTO evidencia(
                        norma_id, tipo, fonte, referencia, valor, hash, coletado_em
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        norma_id,
                        evidence_type,
                        source,
                        reference,
                        value,
                        manifest_hash if evidence_type == "manifesto" else document["content_hash"],
                        item.get("coletado_em") or metadata.get("coletado_em"),
                    ),
                )
                evidence_ids[evidence_type] = int(evidence_cursor.lastrowid)

            for article in document["articles"]:
                cursor = connection.execute(
                    """INSERT INTO dispositivo(
                        norma_id, chave, rotulo, tipo, ordem, texto,
                        linha_inicio, linha_fim
                    ) VALUES (?, ?, ?, 'artigo', ?, ?, ?, ?)""",
                    (
                        norma_id,
                        article["chave"],
                        article["rotulo"],
                        article["ordem"],
                        article["texto"],
                        article["linha_inicio"],
                        article["linha_fim"],
                    ),
                )
                dispositivo_id = int(cursor.lastrowid)
                article_hash = _sha256_text(article["texto"])
                connection.execute(
                    """INSERT INTO versao(
                        dispositivo_id, norma_id, data_inicio, data_fim,
                        texto, sha256, fonte, url_fonte
                    ) VALUES (?, ?, ?, NULL, ?, ?, ?, ?)""",
                    (
                        dispositivo_id,
                        norma_id,
                        _valid_date(metadata.get("data")),
                        article["texto"],
                        article_hash,
                        item.get("fonte") or metadata.get("fonte"),
                        item.get("url_oficial") or metadata.get("url_oficial"),
                    ),
                )
                connection.execute(
                    """INSERT INTO dispositivo_fts(rowid, urn, numero, titulo, rotulo, texto)
                    VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        dispositivo_id,
                        urn,
                        metadata.get("numero") or "",
                        document["title"],
                        article["rotulo"],
                        article["texto"],
                    ),
                )

            revocation = metadata.get("revogacao_por") or item.get("revogacao_por")
            if revocation:
                connection.execute(
                    """INSERT INTO relacao(
                        origem_norma_id, tipo, descricao, fonte, evidencia_id
                    ) VALUES (?, 'revogacao_por', ?, ?, ?)""",
                    (
                        norma_id,
                        str(revocation),
                        item.get("fonte") or metadata.get("fonte") or "manifesto.json",
                        evidence_ids["vigencia"],
                    ),
                )

        connection.execute("INSERT INTO meta(chave, valor) VALUES ('normas', ?)", (str(len(documents)),))
        connection.execute(
            "INSERT INTO meta(chave, valor) VALUES ('dispositivos', ?)",
            (str(connection.execute("SELECT COUNT(*) FROM dispositivo").fetchone()[0]),),
        )
        connection.commit()
        connection.execute("VACUUM")
    finally:
        connection.close()

    database_hash = hashlib.sha256(output_path.read_bytes()).hexdigest()
    check = sqlite3.connect(output_path)
    try:
        counts = {
            table: int(check.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
            for table in ("norma", "dispositivo", "versao", "evidencia")
        }
    finally:
        check.close()
    return BuildResult(
        output=output_path,
        normas=counts["norma"],
        dispositivos=counts["dispositivo"],
        versoes=counts["versao"],
        evidencias=counts["evidencia"],
        database_sha256=database_hash,
        manifest_sha256=manifest_hash,
    )


class Acervo:
    """Facade de consultas sobre uma conexão SQLite do acervo."""

    def __init__(self, connection: sqlite3.Connection, owns_connection: bool = False):
        connection.row_factory = sqlite3.Row
        self.connection = connection
        self._owns_connection = owns_connection

    @classmethod
    def open(cls, path: str | Path) -> "Acervo":
        return cls(sqlite3.connect(Path(path)), owns_connection=True)

    def close(self) -> None:
        if self._owns_connection:
            self.connection.close()
            self._owns_connection = False

    def __enter__(self) -> "Acervo":
        return self

    def __exit__(self, _type: Any, _value: Any, _traceback: Any) -> None:
        self.close()

    @staticmethod
    def _row(row: sqlite3.Row | None) -> dict[str, Any] | None:
        return dict(row) if row is not None else None

    def _resolve_norma(self, value: Any) -> sqlite3.Row | None:
        if isinstance(value, dict):
            value = value.get("urn") or value.get("norma") or value.get("numero")
        if value is None:
            return None
        if isinstance(value, int) or (isinstance(value, str) and value.isdigit() and len(value) > 8):
            row = self.connection.execute("SELECT * FROM norma WHERE id = ?", (int(value),)).fetchone()
            if row:
                return row
        text = str(value).strip()
        row = self.connection.execute("SELECT * FROM norma WHERE urn = ?", (text,)).fetchone()
        if row:
            return row
        row = self.connection.execute("SELECT * FROM norma WHERE arquivo = ?", (text.replace("\\", "/"),)).fetchone()
        if row:
            return row
        row = self.connection.execute(
            "SELECT * FROM norma WHERE lower(arquivo) = lower(?)",
            (Path(text).name,),
        ).fetchone()
        if row:
            return row
        number = re.sub(r"\D", "", text)
        if number:
            rows = self.connection.execute(
                "SELECT * FROM norma WHERE replace(replace(numero, '.', ''), '-', '') = ? ORDER BY data, urn",
                (number,),
            ).fetchall()
            if len(rows) == 1:
                return rows[0]
        return None

    @staticmethod
    def _resolve_key(value: Any) -> str | None:
        if isinstance(value, dict):
            value = value.get("chave") or value.get("referencia") or value.get("dispositivo") or value.get("artigo")
        if value is None:
            return None
        match = REFERENCE_RE.search(str(value))
        return _canonical_article_number(match.group("number")) if match else None

    def buscar(self, consulta: str, limite: int = 20) -> list[dict[str, Any]]:
        tokens = TOKEN_RE.findall(unicodedata.normalize("NFKC", str(consulta)).casefold())
        if not tokens:
            return []
        try:
            match = " AND ".join('"' + token.replace('"', '""') + '"' for token in tokens)
            rows = self.connection.execute(
                """SELECT d.id AS dispositivo_id, n.id AS norma_id, n.urn,
                           n.arquivo, n.numero, n.tipo, n.data, n.titulo,
                           n.status, n.situacao, n.url_oficial,
                           d.chave, d.rotulo, d.tipo AS dispositivo_tipo,
                           d.ordem, d.texto, bm25(dispositivo_fts) AS relevancia
                    FROM dispositivo_fts
                    JOIN dispositivo d ON d.id = dispositivo_fts.rowid
                    JOIN norma n ON n.id = d.norma_id
                    WHERE dispositivo_fts MATCH ?
                    ORDER BY relevancia, n.urn, d.ordem
                    LIMIT ?""",
                (match, max(1, min(int(limite), 100)),),
            ).fetchall()
        except sqlite3.OperationalError:
            return []
        return [self._row(row) for row in rows if row is not None]

    def obter_dispositivo(self, norma: Any, referencia: Any) -> dict[str, Any] | None:
        norma_row = self._resolve_norma(norma)
        key = self._resolve_key(referencia)
        if norma_row is None or key is None:
            return None
        row = self.connection.execute(
            """SELECT d.*, n.urn, n.arquivo, n.numero, n.titulo, n.status,
                       n.situacao, n.url_oficial
                FROM dispositivo d JOIN norma n ON n.id = d.norma_id
                WHERE d.norma_id = ? AND d.chave = ?""",
            (norma_row["id"], key),
        ).fetchone()
        return self._row(row)

    def redacao_em(self, norma: Any, referencia: Any, quando: str | date | None = None) -> dict[str, Any] | None:
        dispositivo = self.obter_dispositivo(norma, referencia)
        if dispositivo is None:
            return None
        if quando is None:
            row = self.connection.execute(
                """SELECT v.*, n.urn, d.chave, d.rotulo, n.status, n.situacao
                    FROM versao v JOIN norma n ON n.id = v.norma_id
                    JOIN dispositivo d ON d.id = v.dispositivo_id
                    WHERE v.dispositivo_id = ?
                    ORDER BY v.data_inicio DESC, v.id DESC LIMIT 1""",
                (dispositivo["id"],),
            ).fetchone()
        else:
            selected = quando.isoformat() if isinstance(quando, date) else str(quando)[:10]
            row = self.connection.execute(
                """SELECT v.*, n.urn, d.chave, d.rotulo, n.status, n.situacao
                    FROM versao v JOIN norma n ON n.id = v.norma_id
                    JOIN dispositivo d ON d.id = v.dispositivo_id
                    WHERE v.dispositivo_id = ? AND v.data_inicio <= ?
                      AND (v.data_fim IS NULL OR ? < v.data_fim)
                    ORDER BY v.data_inicio DESC, v.id DESC LIMIT 1""",
                (dispositivo["id"], selected, selected),
            ).fetchone()
        return self._row(row)

    def _parse_citation(
        self, citation: Any, referencia: Any = None, texto: str | None = None
    ) -> tuple[Any, Any, str | None]:
        if isinstance(citation, dict):
            norma = citation.get("urn") or citation.get("norma") or citation.get("numero")
            reference = citation.get("referencia") or citation.get("dispositivo") or citation.get("artigo")
            quoted = citation.get("texto") or citation.get("texto_citado") or citation.get("redacao")
            return norma, reference, quoted
        if referencia is not None:
            return citation, referencia, texto
        source = str(citation or "")
        urn_match = re.search(r"urn:[^\s,;]+", source, re.IGNORECASE)
        norma: Any = urn_match.group(0) if urn_match else None
        law_match = LAW_RE.search(source)
        if norma is None and law_match:
            norma = law_match.group("number")
            if law_match.group("year"):
                norma = (norma, law_match.group("year"))
        if norma is None and re.search(r"\bCDC\b|c[oó]digo\s+de\s+defesa\s+do\s+consumidor", source, re.IGNORECASE):
            norma = "8078"
        reference_match = re.search(
            r"\bart(?:igo)?\.?\s*(\d+(?:\s*[º°o])?(?:\s*[-‐‑‒–—]\s*[A-Za-z])?)",
            source,
            re.IGNORECASE,
        )
        reference = reference_match.group(1) if reference_match else None
        return norma, reference, texto

    def conferir_citacao(
        self, citation: Any, referencia: Any = None, texto: str | None = None
    ) -> dict[str, Any]:
        norma_value, reference, quoted = self._parse_citation(citation, referencia, texto)
        year: str | None = None
        if isinstance(norma_value, tuple):
            norma_value, year = norma_value
        norma = self._resolve_norma(norma_value)
        if norma is None or reference is None:
            return {
                "status": "sem_dado" if norma_value is None or reference is None else "nao_encontrada",
                "norma": norma_value,
                "referencia": reference,
            }
        if year and str(norma["data"] or "")[:4] != year:
            return {"status": "nao_encontrada", "norma": norma["urn"], "referencia": reference}
        dispositivo = self.obter_dispositivo(norma["urn"], reference)
        if dispositivo is None:
            return {"status": "nao_encontrada", "norma": norma["urn"], "referencia": reference}
        result: dict[str, Any] = {
            "status": "confirmada",
            "norma": norma["urn"],
            "referencia": dispositivo["rotulo"],
            "dispositivo_id": dispositivo["id"],
            "texto": dispositivo["texto"],
            "situacao": norma["situacao"],
            "url_oficial": norma["url_oficial"],
        }
        if str(norma["situacao"] or norma["status"] or "").casefold() == "revogada":
            result["status"] = "revogada"
        if quoted is None or not str(quoted).strip():
            if result["status"] == "confirmada":
                result["status"] = "sem_dado"
            return result
        result["texto_citado"] = str(quoted)
        if _normalize_comparison(str(quoted)) != _normalize_comparison(dispositivo["texto"]):
            result["status"] = "texto_diferente" if result["status"] == "confirmada" else result["status"]
        return result


def _normalize_comparison(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    value = value.replace('"', "").replace("'", "").replace("“", "").replace("”", "")
    return " ".join(value.split())


def abrir_banco(path: str | Path) -> Acervo:
    """Abre um SQLite existente; o chamador deve fechar o objeto retornado."""

    return Acervo.open(path)


def _with_acervo(database: Any) -> tuple[Acervo, bool]:
    if isinstance(database, Acervo):
        return database, False
    if isinstance(database, sqlite3.Connection):
        return Acervo(database), False
    return Acervo.open(database), True


def buscar(database: Any, consulta: str, limite: int = 20) -> list[dict[str, Any]]:
    acervo, close = _with_acervo(database)
    try:
        return acervo.buscar(consulta, limite)
    finally:
        if close:
            acervo.close()


def obter_dispositivo(database: Any, norma: Any, referencia: Any) -> dict[str, Any] | None:
    acervo, close = _with_acervo(database)
    try:
        return acervo.obter_dispositivo(norma, referencia)
    finally:
        if close:
            acervo.close()


def redacao_em(
    database: Any, norma: Any, referencia: Any, quando: str | date | None = None
) -> dict[str, Any] | None:
    acervo, close = _with_acervo(database)
    try:
        return acervo.redacao_em(norma, referencia, quando)
    finally:
        if close:
            acervo.close()


def conferir_citacao(
    database: Any, citation: Any, referencia: Any = None, texto: str | None = None
) -> dict[str, Any]:
    acervo, close = _with_acervo(database)
    try:
        return acervo.conferir_citacao(citation, referencia, texto)
    finally:
        if close:
            acervo.close()

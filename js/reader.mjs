import { DatabaseSync } from 'node:sqlite';
import path from 'node:path';

export function openAcervo(file) {
  return new DatabaseSync(path.resolve(file), { readOnly: true });
}

function rows(statement, params = []) {
  return statement.all(...params).map((row) => ({ ...row }));
}

export function buscar(db, consulta, { limite = 20 } = {}) {
  const tokens = String(consulta ?? '').match(/[\p{L}\p{N}]+/gu) ?? [];
  if (!tokens.length) return [];
  const match = tokens.map((token) => `"${token.replaceAll('"', '""')}"`).join(' AND ');
  return rows(db.prepare(`SELECT d.id AS dispositivo_id, n.urn, n.arquivo, n.numero,
    n.titulo, n.status, n.situacao, d.chave, d.rotulo, d.texto,
    bm25(dispositivo_fts) AS relevancia
    FROM dispositivo_fts JOIN dispositivo d ON d.id=dispositivo_fts.rowid
    JOIN norma n ON n.id=d.norma_id WHERE dispositivo_fts MATCH ?
    ORDER BY relevancia, n.urn, d.ordem LIMIT ?`), [match, Math.max(1, Math.min(Number(limite) || 20, 100))]);
}

function norma(db, value) {
  const text = typeof value === 'object' && value ? (value.urn ?? value.norma ?? value.numero) : value;
  if (text == null) return null;
  const normalized = String(text).replaceAll('\\', '/');
  return db.prepare('SELECT * FROM norma WHERE urn=? OR arquivo=? OR arquivo=? LIMIT 1').get(normalized, normalized, `acervo/${normalized}`) ?? null;
}

function artigo(value) {
  const text = typeof value === 'object' && value ? (value.chave ?? value.referencia ?? value.dispositivo ?? value.artigo) : value;
  const found = String(text ?? '').match(/(?:art(?:igo)?\.?)?\s*(\d+(?:\s*[º°ªo])?(?:\s*-[A-Za-z])*)/i);
  return found ? found[1].replaceAll(/\s+/g, '').replace(/[º°ªo]/gi, '').toUpperCase() : null;
}

export function obter_dispositivo(db, normaRef, referencia) {
  const n = norma(db, normaRef); const key = artigo(referencia);
  if (!n || !key) return null;
  return db.prepare(`SELECT d.*, n.urn, n.arquivo, n.numero, n.titulo, n.status,
    n.situacao, n.url_oficial FROM dispositivo d JOIN norma n ON n.id=d.norma_id
    WHERE d.norma_id=? AND d.chave=?`).get(n.id, key) ?? null;
}

export function redacao_em(db, normaRef, referencia, quando = null) {
  const d = obter_dispositivo(db, normaRef, referencia); if (!d) return null;
  if (!quando) return db.prepare('SELECT * FROM versao WHERE dispositivo_id=? ORDER BY data_inicio DESC,id DESC LIMIT 1').get(d.id) ?? null;
  return db.prepare(`SELECT * FROM versao WHERE dispositivo_id=? AND data_inicio<=?
    AND (data_fim IS NULL OR ? < data_fim) ORDER BY data_inicio DESC,id DESC LIMIT 1`).get(d.id, String(quando).slice(0, 10), String(quando).slice(0, 10)) ?? null;
}

export function conferir_citacao(db, citation, referencia = null, texto = null) {
  const input = typeof citation === 'object' && citation ? citation : { norma: citation, dispositivo: referencia, texto };
  const d = obter_dispositivo(db, input.urn ?? input.norma, input.dispositivo ?? input.referencia ?? input.artigo);
  if (!d) return { status: 'nao_encontrada', texto: null };
  const normalize = (v) => String(v).normalize('NFKC').toLocaleLowerCase().replace(/["'“”]/g, '').replace(/\s+/g, ' ').trim();
  let status = d.situacao === 'revogada' || d.status === 'revogada' ? 'revogada' : 'confirmada';
  if (input.texto == null || String(input.texto).trim() === '') status = status === 'confirmada' ? 'sem_dado' : status;
  else if (normalize(input.texto) !== normalize(d.texto) && status === 'confirmada') status = 'texto_diferente';
  return { status, id: d.id, norma: d.urn, referencia: d.rotulo, texto: d.texto, url_oficial: d.url_oficial };
}

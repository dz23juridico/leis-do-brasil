#!/usr/bin/env node
import readline from 'node:readline';
import { openAcervo, buscar, obter_dispositivo, redacao_em, conferir_citacao } from '../js/reader.mjs';

const dbPath = process.argv[2] ?? process.env.DZ23_ACERVO_DB ?? 'leis-essencial-PARCIAL.sqlite';
const db = openAcervo(dbPath);
const tools = [
  { name: 'buscar', description: 'Busca lexical local no acervo.', inputSchema: { type: 'object', properties: { consulta: { type: 'string' }, limite: { type: 'integer' } }, required: ['consulta'] } },
  { name: 'obter_dispositivo', description: 'Obtém dispositivo literal por norma e artigo.', inputSchema: { type: 'object', properties: { norma: { type: 'string' }, referencia: { type: 'string' } }, required: ['norma', 'referencia'] } },
  { name: 'redacao_em', description: 'Obtém redação disponível na data.', inputSchema: { type: 'object', properties: { norma: { type: 'string' }, referencia: { type: 'string' }, quando: { type: 'string' } }, required: ['norma', 'referencia'] } },
  { name: 'conferir_citacao', description: 'Confere citação contra texto literal.', inputSchema: { type: 'object', properties: { norma: { type: 'string' }, referencia: { type: 'string' }, texto: { type: 'string' } }, required: ['norma', 'referencia'] } },
];
const functions = { buscar: (a) => buscar(db, a.consulta, a), obter_dispositivo: (a) => obter_dispositivo(db, a.norma, a.referencia), redacao_em: (a) => redacao_em(db, a.norma, a.referencia, a.quando), conferir_citacao: (a) => conferir_citacao(db, a.norma ? a : a) };
function reply(id, result, error = null) { process.stdout.write(`${JSON.stringify({ jsonrpc: '2.0', id, ...(error ? { error } : { result })})}\n`); }
const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
rl.on('line', (line) => { if (!line.trim()) return; let req; try { req = JSON.parse(line); } catch { return; }
  try { if (req.method === 'initialize') return reply(req.id, { protocolVersion: '2024-11-05', capabilities: { tools: {} }, serverInfo: { name: 'dz23-acervo', version: '0.1.0' } });
    if (req.method === 'notifications/initialized') return;
    if (req.method === 'tools/list') return reply(req.id, { tools });
    if (req.method === 'tools/call') { const fn = functions[req.params?.name]; if (!fn) return reply(req.id, null, { code: -32601, message: 'tool not found' }); const value = fn(req.params.arguments ?? {}); return reply(req.id, { content: [{ type: 'text', text: JSON.stringify(value) }], structuredContent: value }); }
    return reply(req.id, null, { code: -32601, message: 'method not found' });
  } catch (error) { reply(req.id, null, { code: -32000, message: String(error.message ?? error) }); }
});

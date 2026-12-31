import { spawn } from 'node:child_process';
import { openAcervo, buscar, obter_dispositivo, redacao_em, conferir_citacao } from './reader.mjs';
const dbPath = process.env.DZ23_ACERVO_DB ?? 'leis-essencial-PARCIAL.sqlite';
const db = openAcervo(dbPath);
const found = buscar(db, 'codigo penal');
const article = obter_dispositivo(db, '10406.md', 'Art. 1º');
const version = redacao_em(db, '10406.md', '1', '2026-12-30');
const citation = conferir_citacao(db, { norma: '10406.md', dispositivo: '1', texto: article?.texto });
if (!found.some((row) => row.arquivo === 'acervo/2848.md') || !article || !version || citation.status !== 'confirmada') process.exit(1);
console.log(JSON.stringify({ buscar: found.length, dispositivo: article.id, redacao: Boolean(version), citacao: citation.status }));
db.close();

const child = spawn(process.execPath, ['mcp/server.mjs', dbPath], { stdio: ['pipe', 'pipe', 'inherit'] });
let output = '';
child.stdout.on('data', (chunk) => { output += chunk.toString(); if (output.includes('"tools"')) { child.stdin.write(JSON.stringify({ jsonrpc: '2.0', id: 2, method: 'tools/call', params: { name: 'buscar', arguments: { consulta: 'codigo penal' } } }) + '\n'); } });
child.stdin.write(JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/list', params: {} }) + '\n');
setTimeout(() => { child.kill(); if (!output.includes('"tools"') || !output.includes('structuredContent')) process.exit(1); console.log('MCP=PASS'); }, 800);

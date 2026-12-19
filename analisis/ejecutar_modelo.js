/* Ejecuta el modelo de la web (modelo.js + productos.js) con datos.js y una lista de escenarios de supuestos.
 * Uso: node analisis/ejecutar_modelo.js escenarios.json > resultados.json
 * Cada escenario es un objeto window.SUPUESTOS ({} = supuestos de la web). Devuelve, por escenario,
 * las tres ubicaciones de «¿Dónde abrir?», la facturación que cubre cada una y la cuota de mercado de la primera. */
const fs = require('fs'), vm = require('vm'), path = require('path');
const RAIZ = path.resolve(__dirname, '..');
const FUENTES = ['datos.js', 'modelo.js', 'productos.js'].map(f => [f, fs.readFileSync(path.join(RAIZ, f), 'utf8')]);
const escenarios = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const extra = process.argv[3] === '--teselas';

const CONSULTA = `(() => {
  cells.forEach(c => { c.v = PROD.fact(c); c.site = 0; });
  S.k = 3;
  const s = bestSites();
  const tot = cells.reduce((a, c) => a + c.v, 0);
  const tras = huff([...STORES(), {...s[0], A:1}]);
  return {
    sitios: s.map(x => ({id:x.id, zona:zonaDe(x).name, cubre:x.gain})),
    cuota: tras[tras.length - 1] / tot,
    fact_ciudad: tot,
    ${extra ? "teselas: cells.map(c => ({id:c.id, x:c.x, y:c.y, pop:c.pop, fact:c.v, z:zonaDe(c).name})), agencias: agencias.map(a => ({x:a.x, y:a.y, src:a.src}))," : ''}
  };
})()`;

const salida = escenarios.map(sup => {
  const ctx = vm.createContext({window:{SECTOR:'agencias', SUPUESTOS:sup}, console, Math, JSON});
  for (const [f, src] of FUENTES) vm.runInContext(src, ctx, {filename:f});
  return vm.runInContext(CONSULTA, ctx);
});
process.stdout.write(JSON.stringify(salida));

// node summary.js spec.json [view] -> verdict JSON on stdout (same engine the page runs)
'use strict';
var fs = require('fs');
var E = require('./engine.js');
var spec = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
var model = E.modelFromSpec(spec);
var view = process.argv[3] || 'expected';
var v = E.verdict(model, view);
v.byView = {};
['expected'].concat(spec.scenarios.map(function (s) { return s.id; })).forEach(function (vw) {
  v.byView[vw] = E.rank(model, vw).map(function (r) { return { id: r.id, total: r.total, ko: r.ko }; });
});
v.flips = E.weightFlips(model, view);
v.fragility = E.scoreFragility(model, view).map(function (f) {
  return Object.assign({}, f, { points: isFinite(f.points) ? f.points : null });
});
process.stdout.write(JSON.stringify(v, null, 1));

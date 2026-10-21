// decision_sim engine: pure scoring maths for the decision simulator.
// One source of truth: inlined into the HTML by build.py and run under node by summary.js,
// so the dashboard and the chat headline can never disagree.
// Scores are always oriented "10 = best for the user" (a cheap option scores high on cost).
(function (root) {
  'use strict';

  var BASE = 'base';

  // spec (validated by build.py) -> mutable model the page edits in place
  function modelFromSpec(spec) {
    var cells = {}, p = {}, weights = {};
    spec.criteria.forEach(function (c) { weights[c.id] = c.weight; });
    spec.scenarios.forEach(function (s) {
      var m = {};
      spec.options.forEach(function (o) {
        m[o.id] = {};
        spec.criteria.forEach(function (c) {
          var ov = s.overrides && s.overrides[o.id] && s.overrides[o.id][c.id];
          m[o.id][c.id] = (ov !== undefined && ov !== null) ? ov : spec.scores[o.id][c.id].s;
        });
      });
      cells[s.id] = m;
      p[s.id] = s.p;
    });
    return {
      options: spec.options, criteria: spec.criteria, scenarios: spec.scenarios,
      weights: weights, intakeWeights: Object.assign({}, weights), cells: cells, p: p
    };
  }

  function normP(model) {
    var tot = 0, out = {};
    model.scenarios.forEach(function (s) { tot += Math.max(0, model.p[s.id] || 0); });
    model.scenarios.forEach(function (s) {
      out[s.id] = tot > 0 ? Math.max(0, model.p[s.id] || 0) / tot : 1 / model.scenarios.length;
    });
    return out;
  }

  // cell scores for a view: a scenario id, or 'expected' (probability-weighted across scenarios)
  function matrix(model, view) {
    if (view !== 'expected') return model.cells[view];
    var p = normP(model), m = {};
    model.options.forEach(function (o) {
      m[o.id] = {};
      model.criteria.forEach(function (c) {
        var v = 0;
        model.scenarios.forEach(function (s) { v += p[s.id] * model.cells[s.id][o.id][c.id]; });
        m[o.id][c.id] = v;
      });
    });
    return m;
  }

  // must-haves are judged on Base in the expected view: eligibility is a fact, not an average
  function knockouts(model, view, cells) {
    var m = cells || (view === 'expected' ? model.cells[BASE] : model.cells[view]), out = {};
    model.options.forEach(function (o) {
      out[o.id] = model.criteria.filter(function (c) {
        return c.must && c.must.min !== undefined && m[o.id][c.id] < c.must.min;
      }).map(function (c) { return c.id; });
    });
    return out;
  }

  function totals(model, m, weights) {
    var W = 0, out = {};
    model.criteria.forEach(function (c) { W += weights[c.id]; });
    model.options.forEach(function (o) {
      var t = 0;
      model.criteria.forEach(function (c) { t += weights[c.id] * m[o.id][c.id]; });
      out[o.id] = W > 0 ? t / W : 0;
    });
    return out;
  }

  // ranking: eligible options by total desc, then knocked-out ones
  function rank(model, view, weights, cells, ko) {
    weights = weights || model.weights;
    var m = cells || matrix(model, view);
    var t = totals(model, m, weights), k = ko || knockouts(model, view);
    return model.options.map(function (o) {
      return { id: o.id, total: t[o.id], ko: k[o.id] };
    }).sort(function (a, b) {
      var ea = a.ko.length === 0, eb = b.ko.length === 0;
      if (ea !== eb) return ea ? -1 : 1;
      return b.total - a.total;
    });
  }

  function eligible(r) { return r.filter(function (x) { return x.ko.length === 0; }); }

  // For each criterion: the nearest weight (0-10, others held) at which the leader changes.
  // Totals share a denominator, so leader-vs-rival is linear in the weight: exact roots, no sweep.
  function weightFlips(model, view) {
    var m = matrix(model, view), ko = knockouts(model, view);
    var el = eligible(rank(model, view, model.weights, m, ko));
    if (el.length < 2) return [];
    var L = el[0].id;
    return model.criteria.map(function (c) {
      var w = model.weights[c.id], down = null, up = null;
      var rest = {};
      model.options.forEach(function (o) {
        var a = 0;
        model.criteria.forEach(function (c2) { if (c2.id !== c.id) a += model.weights[c2.id] * m[o.id][c2.id]; });
        rest[o.id] = a;
      });
      el.slice(1).forEach(function (r) {
        var slope = m[r.id][c.id] - m[L][c.id];
        if (slope === 0) return;
        var t = (rest[L] - rest[r.id]) / slope;
        if (t < 0 || t > 10) return;
        if (t < w && (slope < 0) && (!down || t > down.at)) down = { at: t, to: r.id };
        if (t > w && (slope > 0) && (!up || t < up.at)) up = { at: t, to: r.id };
      });
      return { crit: c.id, now: w, down: down, up: up };
    });
  }

  // Which option leads at each weight 0..10 for one criterion (for the range strip).
  function leaderAlong(model, view, critId, steps) {
    steps = steps || 100;
    var m = matrix(model, view), ko = knockouts(model, view), out = [];
    for (var i = 0; i <= steps; i++) {
      var w = Object.assign({}, model.weights);
      w[critId] = 10 * i / steps;
      var el = eligible(rank(model, view, w, m, ko));
      out.push(el.length ? el[0].id : null);
    }
    return out;
  }

  // Points the leader must lose on one criterion (or the runner-up gain) to swap places.
  function scoreFragility(model, view) {
    var m = matrix(model, view), ko = knockouts(model, view);
    var el = eligible(rank(model, view, model.weights, m, ko));
    if (el.length < 2) return [];
    var L = el[0], R = el[1], W = 0;
    model.criteria.forEach(function (c) { W += model.weights[c.id]; });
    return model.criteria.map(function (c) {
      var w = model.weights[c.id];
      var d = w > 0 ? (L.total - R.total) * W / w : Infinity;
      var mustGap = (c.must && c.must.min !== undefined) ? m[L.id][c.id] - c.must.min : null;
      return {
        crit: c.id, points: d,
        leaderCan: m[L.id][c.id] - d >= 1,     // a drop of d stays on the 1-10 scale
        rivalCan: m[R.id][c.id] + d <= 10,
        mustGap: mustGap
      };
    });
  }

  function mulberry32(a) {
    return function () {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      var t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }

  // Win share under noise: each weight x U(0,5..1,5), each score +/-1 (clamped 1-10).
  // Must-haves stay judged on the unperturbed scores. Seeded, so the same inputs give the same number.
  function robustness(model, view, n, seed) {
    n = n || 2000;
    var rnd = mulberry32(seed || 42), m = matrix(model, view), ko = knockouts(model, view);
    var wins = {};
    model.options.forEach(function (o) { wins[o.id] = 0; });
    for (var i = 0; i < n; i++) {
      var w = {}, mm = {};
      model.criteria.forEach(function (c) { w[c.id] = model.weights[c.id] * (0.5 + rnd()); });
      model.options.forEach(function (o) {
        mm[o.id] = {};
        model.criteria.forEach(function (c) {
          mm[o.id][c.id] = Math.min(10, Math.max(1, m[o.id][c.id] + (rnd() * 2 - 1)));
        });
      });
      var el = eligible(rank(model, view, w, mm, ko));
      if (el.length) wins[el[0].id] += 1;
    }
    Object.keys(wins).forEach(function (k) { wins[k] /= n; });
    return wins;
  }

  function band(share) {
    return share >= 0.8 ? 'Robust' : share >= 0.6 ? 'Leaning' : 'Too close to call';
  }

  function verdict(model, view, opts) {
    opts = opts || {};
    var m = matrix(model, view), ko = knockouts(model, view);
    var r = rank(model, view, model.weights, m, ko), el = eligible(r);
    var out = { view: view, ranking: r, leader: el.length ? el[0].id : null, runnerUp: el.length > 1 ? el[1].id : null };
    if (!out.leader) return out;
    out.margin = el.length > 1 ? el[0].total - el[1].total : null;
    var rob = robustness(model, view, opts.n, opts.seed);
    out.robustness = rob;
    out.band = band(rob[out.leader]);
    // nearest flip across all criteria, measured in weight points from where the user has it now
    var best = null;
    weightFlips(model, view).forEach(function (f) {
      [f.down, f.up].forEach(function (x) {
        if (!x) return;
        var dist = Math.abs(x.at - f.now);
        if (!best || dist < best.dist) best = { crit: f.crit, now: f.now, at: x.at, to: x.to, dist: dist };
      });
    });
    out.nearestWeightFlip = best;
    var frag = scoreFragility(model, view).filter(function (f) { return f.leaderCan || f.rivalCan; });
    frag.sort(function (a, b) { return a.points - b.points; });
    out.mostFragileScore = frag.length ? frag[0] : null;
    // drift: did moving the weights after seeing the scores change the answer?
    var intake = eligible(rank(model, view, model.intakeWeights, m, ko));
    var moved = 0;
    model.criteria.forEach(function (c) { moved += Math.abs(model.weights[c.id] - model.intakeWeights[c.id]); });
    out.drift = { moved: moved, intakeLeader: intake.length ? intake[0].id : null };
    out.drift.changedLeader = out.drift.intakeLeader !== out.leader;
    // scenario sweep: who leads in each scenario
    out.byScenario = {};
    model.scenarios.forEach(function (s) {
      var e = eligible(rank(model, s.id));
      out.byScenario[s.id] = e.length ? e[0].id : null;
    });
    return out;
  }

  var api = {
    modelFromSpec: modelFromSpec, matrix: matrix, knockouts: knockouts, totals: totals,
    rank: rank, weightFlips: weightFlips, leaderAlong: leaderAlong, scoreFragility: scoreFragility,
    robustness: robustness, band: band, verdict: verdict, normP: normP
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.DecisionEngine = api;
})(this);

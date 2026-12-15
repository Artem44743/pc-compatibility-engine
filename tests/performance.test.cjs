const { test } = require('node:test');
const assert = require('node:assert/strict');
const compare = require('../app/static/utils/performance.js');

test('CPU index is proportional to cores and boost', () => {
  const result = compare({category: 'cpu', cores: 8, boost: 4}, {category: 'cpu', cores: 4, boost: 4});
  assert.equal(result.difference, 100);
  assert.equal(result.winner, 1);
  assert.match(result.method, /не результат теста/);
});

test('GPU results are compared only for the same benchmark', () => {
  const gpu = (score, name) => ({category: 'gpu', specifications: {benchmark_score: score, benchmark_name: name}});
  assert.equal(compare(gpu(150, 'Test A'), gpu(100, 'Test A')).difference, 50);
  assert.equal(compare(gpu(150, 'Test A'), gpu(100, 'Test B')).unavailable, true);
  assert.equal(compare({category: 'gpu', tdp: 300}, {category: 'gpu', tdp: 150}).unavailable, true);
});

test('missing or invalid CPU inputs do not produce a result', () => {
  assert.equal(compare({category: 'cpu', cores: 8}, {category: 'cpu', cores: 4, boost: 4}).unavailable, true);
  assert.equal(compare({category: 'cpu', cores: 0, boost: 4}, {category: 'cpu', cores: 4, boost: 4}).unavailable, true);
  assert.equal(compare({category: 'memory'}, {category: 'memory'}), null);
});

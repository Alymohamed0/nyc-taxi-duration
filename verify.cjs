const fs = require('node:fs');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const code = ['model.js','predict.js'].map(f=>fs.readFileSync(f,'utf8')).join('\n');
const {taxiModel,estimate}=vm.runInNewContext(code+'\n;({taxiModel,estimate})');
assert.equal(taxiModel.trees.length,160);
for(const [route,expected] of taxiModel.checks) {
  const prediction=estimate(taxiModel,...route);
  assert.ok(Math.abs(prediction.seconds-expected)<1e-6);
  console.log('Python / JS parity:',prediction.seconds.toFixed(3),'seconds');
}

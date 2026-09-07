const test = require('node:test');
const assert = require('node:assert/strict');
const {parseHash, resolveShow, setLabel, csvCell, neighborPositions} = require('../docs/view-utils.js');
test('event IDs disambiguate same-date shows and preserve old date links', () => {
    const shows = [{id: 'early', date: '1970-01-02'}, {id: 'late', date: '1970-01-02'}];
    assert.equal(resolveShow('late', shows), 1);
    assert.equal(resolveShow('1970-01-02', shows), 0);
    assert.deepEqual(parseHash('#early|late'), ['early', 'late']);
    assert.deepEqual(parseHash('#%broken'), []);
});
test('unknown third set is not labeled encore', () => {
    assert.equal(setLabel({ordinal: 3, role: 'unknown', role_status: 'unverified'}), 'Set 3 · role unverified');
});
test('CSV preserves quoting and protects spreadsheet formula interpretation', () => {
    assert.equal(csvCell('A,"B"'), '"A,""B"""');
    assert.equal(csvCell('=1+1'), '"\'=1+1"');
    assert.equal(csvCell(-12.5), '-12.5');
});
test('linear neighbor placement matches the original edge scan including loops', () => {
    const edges = [{source:'a',target:'b'}, {source:'b',target:'b'}, {source:'x',target:'b'}];
    const nodes = new Map([['a',{x:1,y:2}], ['b',{x:3,y:4}]]);
    const actual = neighborPositions(edges,nodes);
    for (const id of ['a','b','x']) {
        const expected = {x:0,y:0,count:0};
        for (const edge of edges) for (const [a,b] of [[edge.source,edge.target],[edge.target,edge.source]]) {
            if (a === id && nodes.has(b)) { const n=nodes.get(b);expected.x+=n.x;expected.y+=n.y;expected.count++; }
        }
        assert.deepEqual(actual.get(id),expected);
    }
});
test('dataset loading falls back to plain JSON and reports failed requests', async () => {
    const {loadDataset} = require('../docs/view-utils.js');
    const original = global.fetch;
    try {
        const calls = [];
        global.fetch = async path => { calls.push(path); return {ok: !path.endsWith('.gz'), status:404, json: async () => ({ok:true})}; };
        assert.deepEqual(await loadDataset('data/test.json'), {ok:true});
        assert.equal(calls.at(-1), 'data/test.json');
        global.fetch = async () => ({ok:false,status:503});
        await assert.rejects(loadDataset('data/test.json'), /503/);
    } finally { global.fetch = original; }
});
